"""Evaluate an assistant that is reached over a WebSocket after a login (the DigitalRx prescribing assistant is one).

Put these in a .env file next to where you run this (never in code or chat):

    DRX_USER=...                   DRX_PASSWORD=...
    DRX_LOGIN_URL=https://hub-stg.h2hdigitalrx.com/auth/session/login
    DRX_WS_URL=wss://hub-stg.h2hdigitalrx.com/ws
    DRX_ORIGIN=https://agent-rx-stg.h2hdigitalrx.com
    DRX_PATIENT_IDS=id1,id2        # one test patient per conversation that runs at the same time (use 2 to run 2 together)
    DRX_PATIENT_NAMES=Full Name,Full Name   # the same patients in the same order; the hub needs patientName to tell a different person from the open one
    DRX_DOCTOR_ID=...              DRX_LOCATION_ID=...
    DRX_STOP_WHEN_READY=1          # 1 (default): a chat that is not scripted ends once every prescription is ready to send (scripts always play out); 0: never

Then:  python examples/drx_websocket.py

What happens for every practice conversation: the login is called once (the token is shared and renewed before it expires), a socket is
opened with the bearer subprotocol and the Origin header, the "connected" frame hands out the session id, every doctor message is sent in
the "process" format, and frames are read until the "result" frame for that message's requestId. The frames before it are shown as a
timeline, and ``extract`` below puts the timings and the tool log next to each reply in the dashboard.

A prescription is never actually sent by this: the hub only sends on a Send-button click, and no message here can make one.
"""
import json
import os
from datetime import datetime

import ys_eval_conversation as ye
from ys_eval_conversation.core.config import load_dotenv

load_dotenv()

TIMING_KEYS = ("wall_ms", "total_ms", "llm_calls", "llm_total_ms", "llm_total_tokens", "llm_cache_hit_rate_pct", "llm_errors", "drx_calls", "drx_total_ms")
STOP_WHEN_READY = os.getenv("DRX_STOP_WHEN_READY", "1") != "0"


def _seconds(call: dict) -> float | None:
    """How long one tool call took, from its start and end times."""
    try:
        return round((datetime.fromisoformat(call["ended_at_utc"]) - datetime.fromisoformat(call["started_at_utc"])).total_seconds(), 2)
    except (KeyError, TypeError, ValueError):
        return None


def all_ready(data: dict) -> bool:
    """Every prescription of the chat is complete and waiting for the Send button: nothing missing, to choose or blocked."""
    if data.get("needs_choice_ids") or data.get("blocked_ids"):
        return False
    states = data.get("prescription_states") or []
    if states:
        return all(s.get("state") == "READY_TO_CONFIRM" and not s.get("missing_required_fields") for s in states)
    return data.get("current_state") == "READY_TO_CONFIRM" and not data.get("missing_required_fields")


def _keep(source: dict, keys: tuple[str, ...]) -> dict:
    return {k: source.get(k) for k in keys if source.get(k) not in (None, "", [], {})}


def prescriptions_on_screen(data: dict) -> list[dict]:
    """One entry per prescription card the doctor sees: these exact values are what a test case can require (drug, strength, quantity...)."""
    cards = []
    for med in data.get("medication_data") or []:
        state = next((x.get("state") for x in data.get("prescription_states") or [] if x.get("prescription_id") == med.get("prescription_id")), None)
        card = {"medication": med.get("medication_name"), "strength": med.get("dosage"), "form": med.get("dosage_form"),
                "route": med.get("route_of_administration"), "quantity": med.get("medication_quantity"),
                "quantity_unit": med.get("quantity_unit"), "quantity_source": med.get("quantity_source"), "directions": med.get("SIG_value"),
                "refills": med.get("refills"), "pharmacy": med.get("summary_pharmacy_name"), "match": med.get("match_status"), "state": state}
        cards.append({k: str(v) for k, v in card.items() if v not in (None, "")})
    return cards


def screen_data(data: dict) -> dict:
    """The rest of what the doctor's screen holds after this turn (state, interactions, allergies...): the reply is only a short line about it."""
    raw = data.get("drug_interaction_response_raw") or {}
    interactions = _keep(data.get("drug_interaction_response") or {}, ("message", "current_medication_only_counts"))
    if raw.get("allergy_interactions"):
        interactions["allergy_interactions"] = str(raw["allergy_interactions"])[:400]
    if raw.get("summary"):
        interactions["summary"] = str(raw["summary"])[:400]
    screen = {"state": data.get("current_state"), "missing": data.get("missing_required_fields") or [],
              "needs_choice": data.get("needs_choice_ids") or [], "blocked": data.get("blocked_ids") or [],
              "pharmacy": (data.get("pharmacy") or {}).get("pharmacyName"), "interactions": interactions,
              "cancelled_this_turn": data.get("medication_cancelled_this_turn"), "ui_blocks": data.get("ui_blocks")}
    allergy = data.get("allergy_response") or {}
    if allergy:                                                    # what the doctor sees when asking about allergies
        screen["allergies_on_file"] = [{k: x.get(k) for k in ("drugName", "reactions", "allergyStatusFlag")} for x in allergy.get("allergies") or []]
    prompt = (data.get("validation") or {}).get("reprompt_message")
    if prompt:
        screen["screen_prompt"] = str(prompt)[:200]
    screen["intent"] = data.get("intent")
    if data.get("suggestions"):                                   # the choices the doctor is asked to pick from
        screen["choices_shown"] = [str(x)[:90] for x in data["suggestions"][:12]]
        screen["choice_count"] = len(data["suggestions"])
    for key in ("pharmacy_options", "pharmacies", "alternatives", "alternates", "allergies", "pbm"):   # shown only when the hub sends them
        if data.get(key):
            screen[key] = str(data[key])[:500]
    return {k: v for k, v in screen.items() if v not in (None, "", [], {}, False)}


def extract(frame: dict) -> dict:
    """The reply, the tools it called, the timings and whether the chat reached its end, from the final ``result`` frame."""
    data = frame.get("data") or {}
    if frame.get("type") == "error":                              # the hub answering in its own words, e.g. "add a medication first"
        return {"reply": data.get("message") or "", "details": {"state": f"hub error: {data.get('code')}"}}
    calls = data.get("tool_dispatch_log") or []
    timing = data.get("timing") or {}
    return {
        "reply": data.get("response") or "",
        # the interaction finding is shown as the call's arguments so the judge can see where a warning came from (not a made-up claim)
        # what is on screen is passed as actions: the judge reads them, and a test case can require exact values from "prescription_on_screen"
        "actions": [{"name": "prescription_on_screen", "args": {**card, "trace": data.get("traceId")}, "result": "shown on the doctor's screen"}
                    for card in prescriptions_on_screen(data)] +
                   [{"name": "screen_data", "args": {"trace": data.get("traceId")},
                     "result": json.dumps(screen_data(data), ensure_ascii=False, default=str)[:2500]}] +
                   [{"name": c.get("tool"), "result": c.get("outcome"),
                     # the hub reports no real arguments, so the call id keeps two different calls from looking like one repeated call
                     "args": {"call": c.get("jsonrpc_id"), **({"hub_finding": str((data.get("drug_interaction_response") or {}).get("message"))[:300]}
                                                              if c.get("tool") == "get_drug_interaction_info" else {})}} for c in calls],
        "goal_done": STOP_WHEN_READY and (all_ready(data) or bool(data.get("send_confirm_prompt_this_turn"))),   # not "ended": scripts play on
        "details": {
            "timing": {k: timing.get(k) for k in TIMING_KEYS},
            "tools": [{"tool": c.get("tool"), "outcome": c.get("outcome"), "attempt": (c.get("attempt") or {}).get("number"),
                       "seconds": _seconds(c), "error_code": c.get("error_code")} for c in calls],
            "tool_time": timing.get("tool_breakdown") or [],         # per tool: DigitalRx ms, model ms, total ms
            "planned": [{k: p.get(k) for k in ("tool", "status", "reason")} for p in data.get("tool_plan_log") or []],
            "state": data.get("current_state"),
            "missing": data.get("missing_required_fields") or [],
            "interactions": (data.get("drug_interaction_response") or {}).get("message"),
            "trace_id": data.get("traceId"),                          # lets the hub team find this turn in their traces
        },
    }


patients = [p.strip() for p in (os.getenv("DRX_PATIENT_IDS") or os.getenv("DRX_PATIENT_ID") or "").split(",") if p.strip()]

names = [n.strip() for n in (os.getenv("DRX_PATIENT_NAMES") or "").split(",") if n.strip()]
with_names = len(names) == len(patients)
message = {
    "type": "process", "text": "{{message}}", "requestId": "{{request_id}}", "sessionId": "{{session_id}}", "jwtToken": "{{jwt}}",
    "patientUniqueIdentifier": "{{patient_uid}}", "doctorId": "{{doctor_id}}", "providerLocationId": "{{provider_location_id}}",
}
if with_names:
    message["patientName"] = "{{patient_name}}"

endpoint = ye.WebSocketEndpoint(
    url=os.environ["DRX_WS_URL"],
    auth=ye.WebSocketAuth(url=os.environ["DRX_LOGIN_URL"], body_template='{"userID": "${DRX_USER}", "password": "${DRX_PASSWORD}"}',
                          token_path="response[0].drxAuthToken", headers={"Content-Type": "application/json", "Accept": "application/json"}),
    subprotocol="bearer.{{token}}",
    headers={"Origin": os.environ["DRX_ORIGIN"]},
    variables={"doctor_id": "${DRX_DOCTOR_ID}", "provider_location_id": "${DRX_LOCATION_ID}"},
    variable_pool=[{"patient_uid": p, **({"patient_name": names[i]} if with_names else {})} for i, p in enumerate(patients)],       # each running conversation holds one patient; extra ones wait for a free one
    message_template=json.dumps(message),
    session_id_path="data.session_id",           # from the "connected" frame
    final_path="type", final_value="result",     # status and streaming frames before it are shown as a timeline
    request_id_path="data.requestId",            # only the result for the message just sent counts
    timeout_s=180,                               # the hub has no timeout of its own; a typical turn takes 5-10 s
    reply_error_codes=["missing_prescription_draft"],   # an "error" frame that is really the assistant asking for a medication
    extract=extract,
)

if __name__ == "__main__":
    if not patients:
        raise SystemExit("Set DRX_PATIENT_IDS (or DRX_PATIENT_ID) in the .env file.")
    ye.serve(endpoint=endpoint, judge_model=os.getenv("JUDGE_MODEL", "groq/openai/gpt-oss-120b"))
