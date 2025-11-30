# Task Analyzer

A web application for analyzing and managing tasks using a smart scoring algorithm.

## Project Structure

```
task-analyzer/
│
├── backend/
│   ├── task_analyzer/
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── cors.py
│   ├── tasks/
│   │   ├── views.py
│   │   ├── scoring.py
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── tests.py
│   └── manage.py
│
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── script.js
│
├── requirements.txt
├── .gitignore
└── README.md
```

## 1. Setup Instructions

```bash
# Clone the repository
git clone https://github.com/Rahul-s27/task-management-system
cd task-analyzer

# Create and activate virtual environment
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the backend
cd backend
python manage.py runserver

# In a separate terminal, open the frontend
# Open frontend/index.html in your browser
```

## 2. How to Run the App

- Start the backend: `python manage.py runserver`
- Open `frontend/index.html` in your browser
- The frontend communicates with the backend at `http://127.0.0.1:8000/api/tasks/`

## 3. API Endpoints

### POST /api/tasks/analyze/
Accepts a list of tasks and returns them sorted by priority score with explanations.

- Request body (flexible):
  - JSON array: `[ {task}, {task} ]`
  - Object with tasks: `{ "tasks": [ {task}, ... ] }`
  - Single task object: `{task}`
- Query param: `?strategy=smart_balance|fastest|high_impact|deadline`
- Response:
  ```json
  {
    "strategy": "smart_balance",
    "results": [
      {
        "title": "...",
        "score": 92.4,
        "explanation": "Very urgent; High importance; Quick win",
        "details": "Urgency=0.97, Importance=0.78, Effort(less-is-better)=0.62, Blocks=0 (score 0.00)",
        "factors": { "urgency": 0.97, "importance": 0.78, "effort": 0.62, "dependencies": 0.00, "penalty": 0.00, "dependents_count": 0 }
      }
    ]
  }
  ```

### GET /api/tasks/suggest/
Returns the top 3 tasks based on the scoring algorithm.

- Accepts the same input shapes as analyze (via GET body or ?tasks=)
- Response:
  ```json
  {
    "top_3": [
      { "title": "...", "score": 92.4, "reason": "Very urgent; High importance; Quick win" },
      ...
    ]
  }
  ```

## 4. Algorithm Explanation (300–500 words)

The scoring algorithm combines four normalized factors into a weighted sum to produce a priority score from 0–100. Each factor is normalized to a 0–1 range:

- **Urgency**: Calculated from due date. Overdue tasks receive the maximum urgency (1.0). For upcoming tasks, urgency decreases linearly over a 30‑day horizon: `urgency = max(0, (30 - days_left) / 30)`. This makes tasks due today very urgent and tasks due in a month non‑urgent.

- **Importance**: User‑provided integer from 1–10, normalized linearly: `importance_score = (importance - 1) / 9`. Higher importance directly increases priority.

- **Effort**: Estimated hours. Lower effort is better (quick wins). We invert and normalize against a configurable `max_hours` (default 8): `effort_score = (max_hours - estimated_hours) / max_hours`. This encourages completing short tasks first.

- **Dependencies**: Count of tasks that depend on the given task. Tasks that unblock many others are prioritized. Normalized by total tasks: `dependency_score = dependents_count / (total_tasks - 1)`.

**Weights**: Four strategies are available:
- `smart_balance`: urgency 0.35, importance 0.35, effort 0.15, dependencies 0.15
- `fastest`: effort 0.70, others 0.10
- `high_impact`: importance 0.70, others 0.10
- `deadline`: urgency 0.70, others 0.10

**Cycle detection**: A depth‑first search detects circular dependencies. Any task in a cycle receives a penalty (default 0.30) and an explanatory note. This prevents infinite loops and flags problematic task graphs.

**Normalization & trade‑offs**: All factors are clipped to 0–1 to avoid extreme values. The weighted sum balances competing priorities; for example, a task with low effort but far deadline can still rank high under the “fastest” strategy. Cycle penalties ensure correctness over pure scoring.

**Explanation**: For each task we provide a concise human‑readable reason (e.g., “Very urgent; High importance; Quick win”) and a detailed breakdown of factor values and any issues.

## 5. Design Decisions

- **Serializers for validation**: Using Django REST Framework serializers ensures type safety and clear error messages without custom parsing.
- **Scoring formula**: A weighted sum is simple, interpretable, and easy to tune. Normalization makes factors comparable.
- **DFS for cycles**: Depth‑first search is O(V+E) and reliably detects cycles without external libraries.
- **No database storage**: Tasks are transient per request, which simplifies deployment and aligns with the assignment’s API‑only design.
- **Custom CORS middleware**: Minimal in‑repo solution avoids extra dependencies and enables frontend development from `file://`.

## 6. Time Breakdown

- Backend (Django setup, scoring, endpoints): ~2 hours
- Frontend (UI, forms, API integration): ~1.5 hours
- Testing (unit tests for scoring): ~30 minutes
- Documentation (README, comments): ~20 minutes

## 7. Bonus Tasks (if done)

- Dependency graph visualization
- Eisenhower matrix view
- Holiday-aware due dates
- Feedback learning system

## 8. Future Improvements

- Allow users to customize sorting weights via UI
- User accounts and persistent task lists
- Task categories and filters
- Analytics dashboard and trends
- Integration with calendar APIs
- Real‑time collaboration
