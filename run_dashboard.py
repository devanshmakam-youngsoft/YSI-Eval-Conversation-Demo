"""Open the dashboard. Keys and the model name come from the .env file next to this script (or from the environment).

    .venv\Scripts\python run_dashboard.py

No assistant is connected here: open the Connect page to enter your voice agent's endpoint, or just score the recorded calls.

Settings (environment or .env): JUDGE_MODEL, SIMULATOR_MODEL, PORT (8001), BASE_PATH (public URL prefix behind a proxy, e.g. /ys-eval/conversational; empty = site root), DASHBOARD_HOST (127.0.0.1; 0.0.0.0 in Docker),
MAX_DURATION_SECONDS (longest one conversation may take, default 1200), DATA_DIR (results folder, default conversational_eval_data next to this file), REQUIRE_LOGIN (0 = no login screen, the local
default; the Docker setup turns it on), EVAL_USERS ("name:password,name2:password2"), EVAL_SECRET (keeps logins valid across restarts).
"""
import os
from pathlib import Path

import ys_eval_conversation as pe
from ys_eval_conversation.core.config import load_dotenv

HERE = Path(__file__).parent
os.chdir(HERE)                      # the .env file and the results folder are looked for here
load_dotenv(str(HERE / ".env"))

HOST = os.getenv("DASHBOARD_HOST") or "127.0.0.1"
LOCAL = HOST in {"127.0.0.1", "localhost"}

pe.serve(
    judge_model=os.getenv("JUDGE_MODEL") or "groq/openai/gpt-oss-120b",
    simulator_model=os.getenv("SIMULATOR_MODEL") or None,
    data_dir=os.getenv("DATA_DIR") or str(HERE / "conversational_eval_data"),
    host=HOST,
    base_path=os.getenv("BASE_PATH") or "",  
    default_max_turns=int(os.getenv("DEFAULT_MAX_TURNS") or 15),  # e.g. /ys-eval/conversational when a proxy serves the dashboard under a path
    max_duration_seconds=int(os.getenv("MAX_DURATION_SECONDS") or 1200),     # one conversation is stopped after this long (20 minutes)
    port=int(os.getenv("PORT") or 8001),
    open_browser=LOCAL,
    require_login=os.getenv("REQUIRE_LOGIN", "0") not in {"0", "false", "no", ""},
    users=os.getenv("EVAL_USERS") or "admin:admin123",
    secret=os.getenv("EVAL_SECRET") or None,
)
