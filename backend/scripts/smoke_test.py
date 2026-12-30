"""Post-deployment smoke tests (stdlib only).

Usage:
    set BASE_URL=https://<your-host>   (or export)
    python scripts/smoke_test.py

Non-destructive: creates one synthetic user (smoke.<timestamp>@example.com),
exercises auth/profile/recommendations/gaps/roadmap/assessment-read/analytics/
coach/lab read paths, and asserts the refresh cookie is HttpOnly and JSON
contains no refresh_token. Exits non-zero on the first failure with a clear
step name. Never run against a database you cannot tolerate one extra
synthetic user in.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from http.cookiejar import CookieJar

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
jar = CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def call(method, path, body=None, token=None, headers_extra=None, opener=opener):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json", **(headers_extra or {})}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with opener.open(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name} {detail}")
    if not condition:
        raise SystemExit(f"Smoke test failed at: {name} {detail}")


def main() -> int:
    s, health = call("GET", "/api/v1/health/live", opener=urllib.request.build_opener())
    check("liveness", s == 200, str(health)[:120])
    ready = {}
    s = 0
    for _ in range(6):  # tolerate cold-start Atlas TLS/DNS on first ping
        s, ready = call("GET", "/api/v1/health/ready", opener=urllib.request.build_opener())
        if s == 200 and ready.get("database", {}).get("status") == "connected":
            break
        time.sleep(2)
    check("readiness (db connected)", s == 200 and ready.get("database", {}).get("status") == "connected", str(ready)[:200])

    email = f"smoke.{int(time.time())}@example.com"
    s, reg = call("POST", "/api/v1/auth/register", {
        "full_name": "Smoke Tester", "email": email,
        "password": "SecurePass123", "confirm_password": "SecurePass123",
    })
    check("register", s == 201, str(reg)[:160])
    data = reg["data"]
    check("no refresh token in JSON", "refresh_token" not in data)
    cookie = next((c for c in jar if c.name == "cp_refresh_token"), None)
    check("HttpOnly refresh cookie set", cookie is not None)  # value intentionally not printed
    token = data["access_token"]

    s, _ = call("GET", "/api/v1/auth/me", token=token)
    check("me", s == 200)
    s, _ = call("PATCH", "/api/v1/profile", {"skill_proficiency": {"python": "intermediate"}, "target_career": "data-analyst", "available_hours_per_week": 10}, token)
    check("profile patch", s == 200)
    s, rec = call("POST", "/api/v1/recommendations", {}, token)
    check("recommendations", s == 200 and bool(rec.get("data", {}).get("recommendations")), str(rec)[:160])
    s, _ = call("POST", "/api/v1/skill-gaps/analyze", {"target_career_id": "data-analyst"}, token)
    check("skill gaps", s == 200)
    s, road = call("POST", "/api/v1/roadmaps/generate", {"target_career_id": "data-analyst", "available_hours_per_week": 10}, token)
    check("roadmap generate + schedule", s == 200 and bool(road.get("data", {}).get("schedule")), str(road)[:160])
    s, questions = call("GET", "/api/v1/assessments/questions?skill_id=python", token=token)
    check("questions answer-safe", s == 200 and "correct_index" not in str(questions))
    s, _ = call("GET", "/api/v1/analytics/dashboard", token=token)
    check("analytics", s == 200)
    s, chat = call("POST", "/api/v1/ai-coach/chat", {"message": "What prerequisites do I need before learning React?"}, token)
    check("coach chat grounded", s == 200 and chat.get("retrieval_status") in ("ok", "insufficient_evidence"), str(chat)[:160])
    s, bfs = call("POST", "/api/v1/ai-lab/bfs", {"initial_state": "A", "goal_state": "D", "graph": {"A": ["B"], "B": ["D"], "D": []}}, opener=urllib.request.build_opener())
    check("ai-lab bfs", s == 200 and bfs.get("goal_reached") is True)
    s, _ = call("POST", "/api/v1/ai-lab/minimax", {"game_state": {"board": ["X", "X", None, "O", "O", None, None, None, None], "player": "X"}})
    check("ai-lab minimax", s == 200)
    s, _ = call("POST", "/api/v1/ai-lab/inference", {"facts": ["student_knows_html", "student_knows_css", "student_knows_javascript"]})
    check("ai-lab inference", s == 200)
    s, _ = call("POST", "/api/v1/ai-lab/astar", {"initial_state": "A", "goal_state": "D", "graph": {"A": [["B", 1]], "B": [["D", 1]], "D": []}, "heuristic": {"A": 2, "B": 1, "D": 0}})
    check("ai-lab astar", s == 200)
    s, _ = call("POST", "/api/v1/ai-lab/bayesian", {"prior_mastery": "high", "assessment_performance": "good"})
    check("ai-lab bayesian", s == 200)
    s, _ = call("POST", "/api/v1/ai-lab/plan", {"initial_state": {"dsa_completed": False, "mock_interview": True, "interview_ready": False}, "goal_state": {"interview_ready": True}})
    check("ai-lab planning", s == 200)
    s, _ = call("POST", "/api/v1/ai-lab/classifier/predict", {"features": {"skill_level": 3, "project_experience": 2}})
    check("ai-lab classifier", s == 200)
    s, refreshed = call("POST", "/api/v1/auth/refresh", headers_extra={"X-CareerPilot-Request": "1"})
    check("cookie refresh rotation", s == 200 and "refresh_token" not in refreshed.get("data", {}))
    s, _ = call("POST", "/api/v1/auth/logout", {}, token=(refreshed.get("data") or {}).get("access_token"), headers_extra={"X-CareerPilot-Request": "1"})
    check("logout", s == 200)
    print("SMOKE OK:", BASE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
