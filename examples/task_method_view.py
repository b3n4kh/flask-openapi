"""Run with uv run --no-default-groups --extra swagger examples/task_method_view.py"""

from flask import Blueprint
from pydantic import BaseModel, Field

from flask_openapi import APIView, OpenAPI, Tag, validate_request

api_view = APIView()
task_tag = Tag(name="tasks", description="Task examples")


class TaskBody(BaseModel):
    title: str = Field(min_length=1)


class Task(TaskBody):
    task_id: int


class TaskPath(BaseModel):
    task_id: int


class TaskList(APIView):
    def get(self):
        """List demo tasks."""
        return []

    @api_view.doc(summary="Preview a task", tags=[task_tag], operation_id="previewTask", responses={200: Task})
    @validate_request()
    def post(self, body: TaskBody):
        """Return a sample ID and the submitted title without saving the task."""
        return {"task_id": 1, "title": body.title}


class TaskDetail(APIView):
    @validate_request()
    def get(self, path: TaskPath):
        """Get a sample task by ID."""
        return {"task_id": path.task_id, "title": "Example task"}

    @api_view.doc(responses={204: None})
    @validate_request()
    def delete(self, path: TaskPath):
        """Simulate deleting a task."""
        return "", 204


app = OpenAPI(__name__)
tasks = Blueprint("tasks", __name__, url_prefix="/api/tasks")
tasks.add_url_rule("", view_func=TaskList.as_view("tasks"))
tasks.add_url_rule("/<int:task_id>", view_func=TaskDetail.as_view("task"))
app.register_blueprint(tasks)

if __name__ == "__main__":
    app.run(port=5051)
