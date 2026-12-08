"""Open the dashboard connected to the DRX prescribing assistant (WebSocket), with the AI doctor and the judge on Groq.

    .venv\Scripts\python run_drx_dashboard.py

The DRX login, hub address and patient ids come from the library's own .env (never commit them). The connector setup is the
library's examples/drx_websocket.py; point DRX_EXAMPLE at it if the library is not in the sibling folder ../conversational_eval.

Settings (environment or .env): DRX_EXAMPLE, DRX_JUDGE_MODEL, DRX_SIMULATOR_MODEL (default groq/openai/gpt-oss-120b), PORT (8002).
"""
import os
import runpy
from pathlib import Path

import ys_eval_conversation as ye
from ys_eval_conversation.core.config import load_dotenv

HERE = Path(__file__).parent
LIBRARY = HERE.parent / "conversational_eval"
os.chdir(LIBRARY if LIBRARY.exists() else HERE)       # the DRX .env is read from the library folder
load_dotenv(str(HERE / ".env"))                       # the model key
load_dotenv(str(LIBRARY / ".env"))                    # the DRX login and ids

example = Path(os.getenv("DRX_EXAMPLE") or LIBRARY / "examples" / "drx_websocket.py")
setup = runpy.run_path(str(example))

ye.serve(
    endpoint=setup["endpoint"],
    port=int(os.getenv("PORT") or 8002),
    open_browser=False,
    require_login=False,
    judge_model=os.getenv("DRX_JUDGE_MODEL") or "groq/openai/gpt-oss-120b",
    simulator_model=os.getenv("DRX_SIMULATOR_MODEL") or "groq/openai/gpt-oss-120b",
)
