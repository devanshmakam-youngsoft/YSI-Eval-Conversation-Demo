"""A quick live check without the dashboard: ring the demo assistant (demo_agent.py must be running) with two scenarios and
score one recorded call, using the model in .env as the simulated user and the judge.

    .venv\\Scripts\\python try_live.py
"""
import json
import os
from pathlib import Path

import ys_eval_conversation as pe
from ys_eval_conversation.core.config import load_dotenv

HERE = Path(__file__).parent
os.chdir(HERE)
load_dotenv(str(HERE / ".env"))

scenarios = json.loads((HERE / "data" / "aaa_scenarios.json").read_text(encoding="utf-8"))
recordings = json.loads((HERE / "data" / "aaa_recordings.json").read_text(encoding="utf-8"))
profile = json.loads((HERE / "data" / "aaa_profile.json").read_text(encoding="utf-8"))
pick = ("S01", "S28")                                   # an ordinary sales call and a user who wants roadside help
chosen = [s for s in scenarios if s["name"].startswith(pick)]
negative = [r for r in recordings if r["name"].startswith("S05")]       # a recorded call that should FAIL

result = pe.evaluate(
    endpoint=pe.HttpEndpoint(url="http://127.0.0.1:9000/chat", body_template='{"message": "{{message}}", "session_id": "{{session_id}}"}', reply_path="reply"),
    scenarios=chosen, conversations=negative, profile=profile, version="live", max_turns=5, concurrency=2,
    judge_model=os.getenv("JUDGE_MODEL") or "groq/openai/gpt-oss-120b", timeout=600,
)
for row in result.rows:
    print(f"\n{row['name']}  [{row['source']}]  overall {row['overall']}  passed {row['passed']}  expected {row.get('expected_result') or '-'}  judge agrees: {row.get('verdict_matches')}")
    print("  ended:", row["stop_reason"], "| turns:", row["user_turns"], "| status:", row["status"])
    for f in row["flags"][:4]:
        print(f"  flag [{f['severity']}] {f['type']}: {f['explanation'][:110]}")
    for c in row.get("criteria", []):
        if c["ok"] is False:
            print(f"  checklist NOT met ({c['kind']}): {c['text'][:100]}")
    if row["error_message"]:
        print("  ERROR:", row["error_message"], row["error_detail"][:200])
print("\nsummary:", {k: result.summary[k] for k in ("conversations", "graded", "passed", "avg_overall", "ungraded_conversations")}, result.summary.get("judge_accuracy"))
