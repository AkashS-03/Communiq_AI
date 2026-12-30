"""Stdlib-only automated API contract parity verifier (Phase 4).

Cross-checks:
1. Every entry in `frontend/src/services/apiContract.ts` has a real non-null path.
2. Every `(method, path)` pair matches an actual `@router.<method>` route in `app/api/routes.py`,
   checking exact HTTP method, segment structure, and path parameter arity/position.
3. Audio upload multipart field names match between `communiqApi.ts` (`audio`) and
   conversation/interview upload routes in `app/api/routes.py` (while legacy
   `/sessions/{session_id}/audio` keeps `file`).
4. `mockAdapter` calls inside `communiqApi.ts` are strictly guarded by `if (USE_MOCK_API)`.
5. Key frontend request/response payload fields exist on Pydantic schemas in `app/schemas.py`.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API_CONTRACT_TS = ROOT / "frontend" / "src" / "services" / "apiContract.ts"
COMMUNIQ_API_TS = ROOT / "frontend" / "src" / "services" / "communiqApi.ts"
ROUTES_PY = ROOT / "app" / "api" / "routes.py"
SCHEMAS_PY = ROOT / "app" / "schemas.py"


def _parse_frontend_contract() -> dict[str, dict[str, str]]:
    text = API_CONTRACT_TS.read_text(encoding="utf-8")
    pattern = re.compile(
        r"(\w+):\s*\{\s*method:\s*'([A-Z]+)',\s*path:\s*(?:'([^']+)'|(null)),",
        re.MULTILINE,
    )
    entries: dict[str, dict[str, str]] = {}
    for key, method, path, is_null in pattern.findall(text):
        assert not is_null, f"Endpoint '{key}' in apiContract.ts still has path: null"
        entries[key] = {"method": method, "path": path}
    return entries


def _parse_backend_routes() -> dict[tuple[str, str], dict]:
    source = ROUTES_PY.read_text(encoding="utf-8")
    tree = ast.parse(source)
    routes: dict[tuple[str, str], dict] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        for dec in node.decorator_list:
            if not isinstance(dec, ast.Call):
                continue
            if not (
                isinstance(dec.func, ast.Attribute)
                and isinstance(dec.func.value, ast.Name)
                and dec.func.value.id == "router"
            ):
                continue
            method = dec.func.attr.upper()
            if not dec.args or not isinstance(dec.args[0], ast.Constant):
                continue
            path = str(dec.args[0].value)
            arg_names = [a.arg for a in node.args.args]
            upload_args = [
                a.arg
                for a in node.args.args
                if a.annotation and isinstance(a.annotation, ast.Name) and a.annotation.id == "UploadFile"
            ]
            routes[(method, path)] = {
                "func": node.name,
                "args": arg_names,
                "upload_args": upload_args,
            }
    return routes


def _canonical_path(path: str) -> str:
    """Normalize `:param` and `{param}` placeholders into positional `{PARAM}` tokens."""
    normalized = re.sub(r":(\w+)", "{PARAM}", path)
    normalized = re.sub(r"\{(\w+)\}", "{PARAM}", normalized)
    return normalized


def _parse_schema_fields() -> dict[str, set[str]]:
    tree = ast.parse(SCHEMAS_PY.read_text(encoding="utf-8"))
    schemas: dict[str, set[str]] = {}
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            fields: set[str] = set()
            for stmt in node.body:
                if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                    fields.add(stmt.target.id)
            schemas[node.name] = fields
    return schemas


def test_all_frontend_endpoints_match_backend_routes_and_params() -> None:
    fe_entries = _parse_frontend_contract()
    be_routes = _parse_backend_routes()
    be_canonical = {
        (method, _canonical_path(path)): (path, info)
        for (method, path), info in be_routes.items()
    }
    assert len(fe_entries) == 18, f"Expected 18 frontend contract entries, got {len(fe_entries)}"

    for key, spec in fe_entries.items():
        canon = _canonical_path(spec["path"])
        route_key = (spec["method"], canon)
        assert route_key in be_canonical, (
            f"Contract mismatch for '{key}': {spec['method']} {spec['path']} (canon: {canon}) not found in routes.py"
        )
        raw_be_path, route_info = be_canonical[route_key]
        fe_params = re.findall(r":(\w+)", spec["path"])
        be_params = re.findall(r"\{(\w+)\}", raw_be_path)
        assert len(fe_params) == len(be_params), (
            f"Param count mismatch for '{key}': FE {fe_params} vs BE {be_params}"
        )
        for param in be_params:
            assert param in route_info["args"], (
                f"Backend handler {route_info['func']} missing path arg '{param}'"
            )


def test_audio_multipart_field_names_match() -> None:
    be_routes = _parse_backend_routes()
    client_text = COMMUNIQ_API_TS.read_text(encoding="utf-8")
    assert "formData.append('audio'" in client_text
    assert be_routes[("POST", "/sessions/{session_id}/audio")]["upload_args"] == ["file"]
    assert be_routes[("POST", "/conversations/{session_id}/turns/audio")]["upload_args"] == ["audio"]
    assert be_routes[("POST", "/interviews/{session_id}/questions/{question_id}/audio")]["upload_args"] == ["audio"]


def test_live_requests_never_call_mock_adapter() -> None:
    lines = COMMUNIQ_API_TS.read_text(encoding="utf-8").splitlines()
    for idx, line in enumerate(lines):
        if "mockAdapter." not in line:
            continue
        prev_line = lines[idx - 1] if idx > 0 else ""
        guarded = "if (USE_MOCK_API)" in line or "if (USE_MOCK_API)" in prev_line
        assert guarded, f"mockAdapter called outside USE_MOCK_API guard on line {idx + 1}: {line.strip()}"


def test_communiq_api_passes_required_route_params() -> None:
    text = COMMUNIQ_API_TS.read_text(encoding="utf-8")
    assert "params: { sessionId }" in text
    assert "params: { sessionId, questionId }" in text


def test_cors_allows_patch_and_options() -> None:
    main_text = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    assert '"PATCH"' in main_text
    assert '"OPTIONS"' in main_text


def test_schema_fields_match_frontend_requests_and_responses() -> None:
    schemas = _parse_schema_fields()
    assert {"email", "name", "password"}.issubset(schemas["Register"])
    assert {"email", "password"}.issubset(schemas["Login"])
    assert {"access_token", "token_type"}.issubset(schemas["Token"])
    assert {"name"}.issubset(schemas["ProfileUpdate"])
    assert {"currentPassword", "newPassword"}.issubset(schemas["PasswordChange"])
    assert {"success", "reauthRequired"}.issubset(schemas["PasswordChangeOut"])
    assert {"topicId", "difficulty"}.issubset(schemas["ConversationStartIn"])
    assert {"text"}.issubset(schemas["ConversationTextTurnIn"])
    assert {"roleTitle", "interviewType", "difficulty", "questionCount"}.issubset(
        schemas["InterviewConfigIn"]
    )
    assert {
        "sessionId",
        "sessionTitle",
        "category",
        "completedAt",
        "durationSeconds",
        "scores",
        "summary",
        "strengths",
        "areasToImprove",
        "corrections",
        "transcriptTurns",
    }.issubset(schemas["FeedbackReportOut"])
    assert {
        "totalSessions",
        "weeklySessionsCompleted",
        "weeklyGoalSessions",
        "streakDays",
        "averageScore",
        "grammarScore",
        "vocabularyScore",
        "fluencyScore",
        "scoreDeltaPercent",
        "recentSessions",
        "progressSeries",
    }.issubset(schemas["DashboardSummaryOut"])
    assert {
        "range",
        "totalSessions",
        "totalMinutes",
        "averageWpm",
        "fillerWordRate",
        "averageScore",
        "grammarScore",
        "vocabularyScore",
        "fluencyScore",
        "deltas",
        "trendSeries",
        "categoryBreakdown",
        "weeklyVolume",
    }.issubset(schemas["AnalyticsSummaryOut"])
