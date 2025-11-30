from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .scoring import score_tasks
from .serializers import TaskSerializer


def _parse_tasks_from_request(request):
    data = request.data
    qp = request.query_params.get("tasks")
    if qp:
        try:
            data = __import__("json").loads(qp)
        except Exception:
            return None, {"error": "Invalid 'tasks' query parameter. Must be JSON."}

    if isinstance(data, bytes):
        try:
            data = data.decode()
        except Exception:
            pass
    if isinstance(data, str):
        try:
            data = __import__("json").loads(data)
        except Exception:
            # try raw body string as JSON
            try:
                data = __import__("json").loads((request.body or b"").decode())
            except Exception:
                return None, {"error": "Body is a string but not valid JSON"}
    elif not data:
        # attempt parsing raw body
        try:
            data = __import__("json").loads((request.body or b"").decode())
        except Exception:
            pass

    if isinstance(data, list):
        return data, None
    if isinstance(data, dict):
        if "tasks" in data and isinstance(data["tasks"], list):
            return data["tasks"], None
        if "tasks" in data and isinstance(data["tasks"], dict):
            return [data["tasks"]], None
        return [data], None
    return None, {"error": "Provide tasks as JSON array, { 'tasks': [...] }, or a single task object."}


@api_view(["POST"])
def analyze_tasks(request):
    strategy = request.query_params.get("strategy", "smart_balance")
    tasks_payload, parse_err = _parse_tasks_from_request(request)
    if parse_err:
        return Response(parse_err, status=status.HTTP_400_BAD_REQUEST)

    # Validate tasks one-by-one to report indexed errors
    valid: list = []
    errors: list = []
    for i, t in enumerate(tasks_payload):
        s = TaskSerializer(data=t)
        if s.is_valid():
            valid.append(s.validated_data)
        else:
            errors.append({"index": i, "errors": s.errors})

    if errors:
        return Response({"errors": errors}, status=status.HTTP_400_BAD_REQUEST)

    # Score tasks using selected strategy
    results = score_tasks(valid, strategy=strategy)

    # Shape response per assignment: only 'results'
    shaped = []
    for item in results:
        item_copy = dict(item)
        concise = item_copy.pop("reason", None)
        detailed = item_copy.get("explanation")
        if concise:
            item_copy["explanation"] = concise
            item_copy["details"] = detailed
        shaped.append(item_copy)

    return Response({"strategy": strategy, "results": shaped}, status=status.HTTP_200_OK)


@api_view(["GET"])
def suggest_tasks(request):
    """
    Returns top 3 tasks based on scoring.
    Accepts JSON list (same format as analyze).
    Example:
        GET /api/tasks/suggest/
        Body: [{"title": "...", ... }]
    """
    tasks_payload, parse_err = _parse_tasks_from_request(request)
    if parse_err:
        return Response(parse_err, status=status.HTTP_400_BAD_REQUEST)

    # Validate tasks
    valid_tasks = []
    errors = []
    for idx, t in enumerate(tasks_payload):
        s = TaskSerializer(data=t)
        if s.is_valid():
            valid_tasks.append(s.validated_data)
        else:
            errors.append({"index": idx, "errors": s.errors})

    if errors:
        return Response(
            {"detail": "Validation failed", "errors": errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Score using default strategy
    results = score_tasks(valid_tasks)

    # Pick top 3
    top = results[:3]

    simplified = [
        {"title": t["title"], "score": t["score"], "reason": t.get("reason")}
        for t in top
    ]

    return Response({"top_3": simplified}, status=status.HTTP_200_OK)
