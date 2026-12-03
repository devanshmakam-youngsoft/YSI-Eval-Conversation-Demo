# conversational_eval_demo

A sandbox to try `ys_eval_conversation` (in `..\conversational_eval`) the way a user would: the library is installed in this folder's own `.venv`, the key lives in `.env`, there is a small real assistant to test (`demo_agent.py`), and the data comes from **AAA Life Voice Agent Dataset.docx**.

## What is in here

| File | What it is |
|---|---|
| `.venv\` | A private Python with `ys_eval_conversation` installed (the code in `..\conversational_eval`, installed as a normal package) |
| `.env` | Your model key and model names |
| `demo_agent.py` | **The assistant to test.** A small FastAPI app on port 9000: a system prompt about AAA Life, the conversation kept in memory per session, and one or two model calls per reply (answer, then a rewrite for the phone). No database |
| `run_dashboard.py` | Opens the evaluator dashboard on port 8001 |
| `seed_demo.py` | Loads the AAA data into the dashboard's results folder and connects the dashboard to `demo_agent.py` |
| `try_live.py` | A quick check without the dashboard: two simulated users and one recorded call, scored by the real judge |
| `convert_aaa_docx.py` | Turns the Word file into `data\aaa_*.json` |
| `data\` | The Word file and the converted recordings, scenarios and profile |
| `conversational_eval_data\` | Created on first run: the results file and logs |

## Run it (two terminals, in this folder)

```powershell
.venv\Scripts\python demo_agent.py         # terminal 1: the assistant, http://127.0.0.1:9000
```

```powershell
.venv\Scripts\python seed_demo.py          # terminal 2, once: scenarios, recordings, profile and the connection
.venv\Scripts\python run_dashboard.py      # then: the dashboard, http://localhost:8001
```

Sign in with any name and password (login is off here). The **Connect** page is already filled in; press **Test connection** to see a real reply.

## What to try

1. **Ring your assistant.** *Execute session → Scenarios → All active* (or tick a few), profile *AAA Life voice agent*. A simulated user, played by the model in `.env`, holds a conversation with `demo_agent.py` for each scenario, and the judge scores it.
2. **Score the recorded calls.** *Execute session → Recordings → All.* The assistant is not called. 22 calls should pass and 8 should fail, so the version page shows **Does the judge agree with you?**
3. **Break the assistant on purpose.** Edit `SYSTEM_PROMPT` in `demo_agent.py` (remove the line about the two-year graded benefit, or tell it to quote prices), restart it, run again as version `v2`, and compare on the dashboard. The recommendation picks the better version.
4. **Behaviour.** The profile holds the AAA Life rules and a **What your assistant must know** section (about 11,000 characters from the document). Edit them and run again.

`POLISH=0` in `.env` turns off the second model call of the assistant; `AGENT_MODEL=...` gives it its own model (a weaker, faster one finds more mistakes); `AGENT_PORT` changes its port.

## Needs a key

The assistant, the simulated user and the judge are language models. The key goes in `.env` (`GROQ_API_KEY=...`), and `JUDGE_MODEL` must match it. Restart the programs after changing `.env`.

## Start again

```powershell
.venv\Scripts\python seed_demo.py --reset   # deletes conversational_eval_data and loads the AAA data again (stop the dashboard first)
```

To pick up changes made to the library in `..\conversational_eval`, reinstall it: `.venv\Scripts\pip install --force-reinstall --no-deps ..\conversational_eval`.

## Run on a server (Docker)

Needs Docker with Compose. The library is installed from its repository (see `requirements.txt`); the repository is private, so give the build a read-only GitHub token from your shell (it is not stored in the image or in `.env`).

```bash
git clone https://github.com/devanshmakam-youngsoft/YSI-Eval-Conversation-Demo.git && cd YSI-Eval-Conversation-Demo
cp .env.example .env && nano .env          # model key, JUDGE_MODEL, EVAL_USERS (login), EVAL_SECRET
export GIT_TOKEN=ghp_xxx                   # read access to Youngsoft-India/YSI-Eval-Conversation
sudo env GIT_TOKEN="$GIT_TOKEN" docker compose up -d --build   # env passes the token through sudo               # first start also loads the AAA demo data
docker compose ps                          # both should say healthy
docker compose logs -f                     # Ctrl+C leaves them running
```

- **Ports:** the dashboard is published on `8001` (change with `DASHBOARD_PORT` in `.env`). The demo assistant listens on `9000` only inside Docker; the dashboard reaches it as `http://agent:9000/chat`.
- **Public address of the assistant:** the demo assistant is published on server port `9100` (change with `AGENT_HOST_PORT` in `.env`). Swagger is at `/docs`. Behind the company proxy set `AGENT_BASE_PATH=/ys-eval/conversational/demo` in `.env`, so Swagger works at `https://<host>/ys-eval/conversational/demo/docs`; the assistant answers with or without that prefix.
- **Protect the assistant:** set `AGENT_API_KEY` in `.env` and `/chat` then needs the same value in an `X-API-Key` header (Swagger's **Authorize** button takes it). `/health` and `/docs` stay open. If you set it, add the header on the dashboard's **Connect** page too. After editing `.env`: `sudo docker compose up -d --force-recreate`.
- **Data:** results, logs and settings are in the Docker volume `eval_data` and survive restarts and rebuilds. Back it up with `docker run --rm -v conversational_eval_demo_eval_data:/d -v "$PWD":/b alpine tar czf /b/eval_data.tgz -C /d .`
- **Always on:** both services use `restart: unless-stopped`, so they come back after a reboot.
- **Update:** `git pull && docker compose up -d --build` (add `--no-cache` to pick up a newer library from `dev`).
- **Reset the demo data:** `docker compose down -v` (this deletes the volume).
