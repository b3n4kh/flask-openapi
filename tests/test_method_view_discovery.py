import pytest
from openapi_spec_validator import validate

from examples.task_method_view import app
from flask_openapi import APIBlueprint, APIView, OpenAPI


def test_task_method_view():
    client = app.test_client()
    spec = client.get("/openapi/openapi.json").json
    validate(spec)
    paths = spec["paths"]
    assert set(paths["/api/tasks"]) == {"get", "post"}
    post = paths["/api/tasks"]["post"]
    assert paths["/api/tasks"]["get"]["summary"] == "List demo tasks."
    assert post["summary"] == "Preview a task"
    assert post["operationId"] == "previewTask"
    assert post["tags"] == ["tasks"]
    assert spec["tags"] == [{"name": "tasks", "description": "Task examples"}]
    assert post["responses"]["200"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/Task"}
    assert post["description"] == "Return a sample ID and the submitted title without saving the task."
    assert post["requestBody"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/TaskBody"}
    detail = paths["/api/tasks/{task_id}"]
    assert set(detail) == {"get", "delete"}
    assert detail["get"]["parameters"][0]["name"] == "task_id"
    assert detail["delete"]["responses"]["204"] == {"description": "No Content"}

    assert client.get("/api/tasks").json == []
    assert client.post("/api/tasks", json={"title": "Test"}).json == {"task_id": 1, "title": "Test"}
    assert client.post("/api/tasks", json={"title": ""}).status_code == 422
    assert client.get("/api/tasks/23").json["task_id"] == 23
    assert client.delete("/api/tasks/23").status_code == 204


def test_method_view_doc_overrides_are_scoped_to_each_route():
    api = OpenAPI(__name__, responses={404: None})
    views = APIView()

    class Items(APIView):
        @views.doc(description="Explicit description", deprecated=True)
        def get(self):
            """List items.
            Inferred description.
            """
            return []

        @views.doc(doc_ui=False)
        def post(self):
            return "", 204

    view = Items.as_view("items")
    api.add_url_rule("/items", view_func=view)
    api.add_url_rule("/alias", view_func=view)
    paths = api.api_doc["paths"]
    assert set(paths["/items"]) == {"get"}
    operation = paths["/items"]["get"]
    assert operation["description"] == "Explicit description"
    assert operation["deprecated"] is True
    assert "404" in operation["responses"]
    assert operation["operationId"] != paths["/alias"]["get"]["operationId"]
    assert api.test_client().post("/items").status_code == 204


@pytest.mark.parametrize("view_first", [False, True])
def test_mixed_registration_collects_once_per_path_and_method(view_first):
    api = OpenAPI(__name__)
    views = APIView()
    blueprint = APIBlueprint("items", __name__)

    @views.route("/classic")
    class Items(APIView):
        @views.doc(summary="List items")
        def get(self):
            return []

    @blueprint.post("/items", operation_id="createItem")
    def create_item():
        return "", 201

    api.register_api_view(views)
    if not view_first:
        api.register_api(blueprint)
    api.add_url_rule("/items", view_func=Items.as_view("items"), methods=["GET"])
    assert api.paths["/items"].get.operationId != api.paths["/classic"].get.operationId
    if view_first:
        api.register_api(blueprint)
    assert blueprint.paths["/items"].get is None

    spec = api.api_doc
    validate(spec)
    assert set(spec["paths"]["/classic"]) == {"get"}
    assert set(spec["paths"]["/items"]) == {"get", "post"}
    assert spec["paths"]["/items"]["post"]["operationId"] == "createItem"
    api.generate_spec_json()
    assert api.api_doc == spec


def test_registration_respects_restricted_methods_and_refreshes_cached_spec():
    api = OpenAPI(__name__)
    assert api.api_doc["paths"] == {}

    class Items(APIView):
        def get(self):
            return []

        def post(self):
            return "", 201

    api.add_url_rule("/items", view_func=Items.as_view("items"), methods=iter(["post"]))
    assert set(api.api_doc["paths"]["/items"]) == {"post"}
    assert api.test_client().get("/items").status_code == 405
