"""Load the converted AAA Life data into the demo's results folder, so the dashboard opens with everything in place:
the behaviour profile "AAA Life voice agent", 30 scenarios, 30 recorded phone calls, and the connection to demo_agent.py.

    .venv\\Scripts\\python seed_demo.py            add the data (nothing happens if it is already there)
    .venv\\Scripts\\python seed_demo.py --reset    delete the demo's results folder first and load it again

Stop the dashboard before running this.
"""
import json
import os
import shutil
import sys
from pathlib import Path

from ys_eval_conversation.schemas.connection import HttpConfig
from ys_eval_conversation.schemas.conversations import ConversationInput
from ys_eval_conversation.schemas.profiles import ProfileInput
from ys_eval_conversation.schemas.scenarios import ScenarioInput
from ys_eval_conversation.services.db_services import CONNECTION_KEY, EvalStore

HERE = Path(__file__).parent
DATA_DIR = Path(os.getenv("DATA_DIR") or HERE / "conversational_eval_data")
AGENT_URL = os.getenv("AGENT_URL") or "http://127.0.0.1:9000/chat"     # demo_agent.py (in Docker: http://agent:9000/chat)


def load(name: str) -> object:
    """A converted data file."""
    path = HERE / "data" / name
    if not path.exists():
        raise SystemExit(f"{path.name} is missing: run  .venv\\Scripts\\python convert_aaa_docx.py  first.")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    """Seed the store."""
    if "--reset" in sys.argv and DATA_DIR.exists():
        shutil.rmtree(DATA_DIR)
    store = EvalStore(DATA_DIR / "store.json")
    try:
        if store.get_setting(CONNECTION_KEY) is None:       # connect the dashboard to demo_agent.py, so the Connect page is already filled in
            store.set_setting(CONNECTION_KEY, HttpConfig(url=AGENT_URL, body_template='{"message": "{{message}}", "session_id": "{{session_id}}"}',
                                                         reply_path="reply").model_dump())
        if store.list_scenarios():
            print("The demo data is already loaded (use --reset to load it again).")
            return
        scenarios = store.create_scenarios([ScenarioInput(**s) for s in load("aaa_scenarios.json")])          # type: ignore[union-attr]
        recordings = store.create_conversations([ConversationInput(**c) for c in load("aaa_recordings.json")])  # type: ignore[union-attr]
        profile = store.create_profile(ProfileInput(**load("aaa_profile.json")))                              # type: ignore[arg-type]
        print(f"Loaded {len(scenarios)} scenarios, {len(recordings)} recorded calls and the profile '{profile['name']}' into {DATA_DIR}")
    finally:
        store.close()


if __name__ == "__main__":
    main()
