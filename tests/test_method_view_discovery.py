from openapi_spec_validator import validate

from examples.task_method_view import app


def test_task_method_view():
    client = app.test_client()
    spec = client.get("/openapi/openapi.json").json
    validate(spec)
    paths = spec["paths"]
    assert set(paths["/api/tasks"]) == {"get", "post"}
    post = paths["/api/tasks"]["post"]
    assert post["summary"] == "Preview a task."
    assert post["description"] == "Return a sample ID and the submitted title without saving the task."
    assert post["requestBody"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/TaskBody"}
    detail = paths["/api/tasks/{task_id}"]
    assert set(detail) == {"get", "delete"}
    assert detail["get"]["parameters"][0]["name"] == "task_id"

    assert client.get("/api/tasks").json == []
    assert client.post("/api/tasks", json={"title": "Test"}).json == {"task_id": 1, "title": "Test"}
    assert client.post("/api/tasks", json={"title": ""}).status_code == 422
    assert client.get("/api/tasks/23").json["task_id"] == 23
    assert client.delete("/api/tasks/23").status_code == 204
