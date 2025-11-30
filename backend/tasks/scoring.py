from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional, Set, Tuple


@dataclass(frozen=True)
class Weights:
    urgency: float = 0.35
    importance: float = 0.35
    effort: float = 0.15
    dependencies: float = 0.15
    cycle_penalty: float = 0.3


# Strategy presets
STRATEGIES: Dict[str, Weights] = {
    "smart_balance": Weights(
        urgency=0.35, importance=0.35, effort=0.15, dependencies=0.15, cycle_penalty=0.30
    ),
    "fastest": Weights(
        urgency=0.10, importance=0.10, effort=0.70, dependencies=0.10, cycle_penalty=0.20
    ),
    "high_impact": Weights(
        urgency=0.10, importance=0.70, effort=0.10, dependencies=0.10, cycle_penalty=0.20
    ),
    "deadline": Weights(
        urgency=0.70, importance=0.10, effort=0.10, dependencies=0.10, cycle_penalty=0.20
    ),
}


def _clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def _normalize(value: float, vmin: float, vmax: float) -> float:
    if vmax <= vmin:
        return 0.0
    return _clip((value - vmin) / (vmax - vmin))


def _days_until(d: date, today: date) -> int:
    return (d - today).days


def _build_graph(tasks: List[Dict]) -> Tuple[Dict[str, Set[str]], Dict[str, Set[str]]]:
    title_to_deps: Dict[str, Set[str]] = {}
    dep_to_dependents: Dict[str, Set[str]] = {}
    for t in tasks:
        title = str(t.get("title", "")).strip()
        if not title:
            # Skip tasks without a valid title in the graph
            continue
        deps = t.get("dependencies") or []
        deps_clean = {str(d).strip() for d in deps if str(d).strip()}
        title_to_deps[title] = deps_clean
        for dep in deps_clean:
            dep_to_dependents.setdefault(dep, set()).add(title)
    # Ensure every node exists in both maps
    for title in set(title_to_deps.keys()) | set(dep_to_dependents.keys()):
        title_to_deps.setdefault(title, set())
        dep_to_dependents.setdefault(title, set())
    return title_to_deps, dep_to_dependents


def _detect_cycles(adj: Dict[str, Set[str]]) -> Set[str]:
    visited: Set[str] = set()
    stack: Set[str] = set()
    in_cycle: Set[str] = set()

    def dfs(u: str):
        if u in stack:
            in_cycle.update(stack)
            return
        if u in visited:
            return
        visited.add(u)
        stack.add(u)
        for v in adj.get(u, ()):  # u depends on v
            dfs(v)
        stack.remove(u)

    for node in adj.keys():
        if node not in visited:
            dfs(node)
    return in_cycle


def score_tasks(
    tasks: List[Dict],
    strategy: str = "smart_balance",
    weights: Optional[Weights] = None,
    *,
    today: Optional[date] = None,
    horizon_days: float = 30.0,
    max_hours: Optional[float] = 8.0,
) -> List[Dict]:
    w = weights or STRATEGIES.get(strategy, STRATEGIES["smart_balance"]) 
    today = today or date.today()

    title_to_deps, dep_to_dependents = _build_graph(tasks)
    in_cycle = _detect_cycles(title_to_deps)

    # Derived values for normalization
    total_nodes = max(1, len(title_to_deps))
    max_effort = max_hours if (max_hours and max_hours > 0) else 8.0

    results: List[Dict] = []

    for t in tasks:
        title = str(t.get("title", "")).strip()
        due = t.get("due_date")
        hours = t.get("estimated_hours")
        importance = t.get("importance")

        issues: List[str] = []

        # Field presence and types (defensive; serializer should have validated already)
        if not title:
            issues.append("Missing title")
        # Importance score [0..1] using (importance-1)/9
        try:
            imp_raw = float(importance)
        except Exception:
            imp_raw = 1.0
            issues.append("Invalid importance")
        imp_score = _clip((imp_raw - 1.0) / 9.0)

        # Urgency: closer due date => higher score; past due treated as max urgency
        if isinstance(due, date):
            days = _days_until(due, today)
            if days < 0:
                urg_score = 1.0
                issues.append("Past due date")
            else:
                urg_score = 1.0 - _clip(days / max(horizon_days, 1.0))
        else:
            urg_score = 0.0
            issues.append("Missing or invalid due_date")

        # Effort: lower hours => higher score. Normalize by dataset max.
        try:
            hours_f = float(hours)
        except Exception:
            hours_f = None
        if hours_f is None:
            eff_score = 0.5
            issues.append("Missing estimated_hours")
        else:
            eff_score = (max_effort - hours_f) / max_effort
            eff_score = _clip(eff_score)

        # Dependency impact: tasks that unblock many others rank higher
        out_deg = len(dep_to_dependents.get(title, set())) if title else 0
        dep_score = _clip(out_deg / max(1, total_nodes - 1))

        # Combine
        base_score = (
            w.urgency * urg_score
            + w.importance * imp_score
            + w.effort * eff_score
            + w.dependencies * dep_score
        )

        penalty = 0.0
        if title in in_cycle:
            penalty += w.cycle_penalty
            issues.append("Circular dependency detected")

        final_score = _clip(base_score - penalty)

        # Human-readable reason (concise summary)
        reasons: List[str] = []
        if urg_score >= 0.8:
            reasons.append("Very urgent")
        elif urg_score >= 0.5:
            reasons.append("Somewhat urgent")
        if imp_score >= 0.8:
            reasons.append("High importance")
        elif imp_score >= 0.5:
            reasons.append("Medium importance")
        if eff_score >= 0.7:
            reasons.append("Quick win")
        elif eff_score <= 0.3:
            reasons.append("High effort")
        if dep_score >= 0.5:
            reasons.append("Unblocks many tasks")
        if penalty > 0:
            reasons.append("Cycle penalty applied")
        if not reasons:
            reasons.append("Balanced factors")

        # Detailed explanation for debugging/traceability
        explanation_parts: List[str] = [
            f"Urgency={urg_score:.2f}",
            f"Importance={imp_score:.2f}",
            f"Effort(less-is-better)={eff_score:.2f}",
            f"Blocks={out_deg} (score {dep_score:.2f})",
        ]
        if penalty > 0:
            explanation_parts.append(f"Penalty={penalty:.2f} for cycles")
            explanation_parts.append("Cycle detected")
        if issues:
            explanation_parts.append("Issues: " + "; ".join(issues))
        explanation = ", ".join(explanation_parts)

        display_score = round(final_score * 100.0, 1)
        result = {
            **t,
            "score": display_score,
            "reason": "; ".join(reasons),
            "explanation": explanation,
            "factors": {
                "urgency": urg_score,
                "importance": imp_score,
                "effort": eff_score,
                "dependencies": dep_score,
                "penalty": penalty,
                "dependents_count": out_deg,
            },
        }
        results.append(result)

    results.sort(key=lambda x: x.get("score", 0.0), reverse=True)
    return results
