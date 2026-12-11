"""Open the dashboard connected to the DRX prescribing assistant (WebSocket), with the AI doctor and the judge on Groq.

    .venv\Scripts\python run_drx_dashboard.py

Put these in the .env file next to this script (never commit it): the Groq key (GROQ_API_KEY) and the DRX login and ids
(DRX_USER, DRX_PASSWORD, DRX_PATIENT_ID, DRX_DOCTOR_ID, DRX_LOCATION_ID, DRX_LOGIN_URL, DRX_WS_URL, DRX_ORIGIN).
The connector setup is drx_websocket.py next to this file. Results are kept in the conversational_eval_data folder next to this file.

Settings (environment or .env): DRX_JUDGE_MODEL, DRX_SIMULATOR_MODEL (default groq/openai/gpt-oss-120b), PORT (8002), DATA_DIR.
"""
import os
import runpy
from pathlib import Path

import ys_eval_conversation as ye
from ys_eval_conversation.core.config import load_dotenv

HERE = Path(__file__).parent
os.chdir(HERE)
load_dotenv(str(HERE / ".env"))

setup = runpy.run_path(str(HERE / "drx_websocket.py"))

ye.serve(
    endpoint=setup["endpoint"],
    data_dir=os.getenv("DATA_DIR") or str(HERE / "conversational_eval_data"),
    port=int(os.getenv("PORT") or 8002),
    open_browser=False,
    require_login=False,
    judge_model=os.getenv("DRX_JUDGE_MODEL") or "groq/openai/gpt-oss-120b",
    simulator_model=os.getenv("DRX_SIMULATOR_MODEL") or "groq/openai/gpt-oss-120b",
)
