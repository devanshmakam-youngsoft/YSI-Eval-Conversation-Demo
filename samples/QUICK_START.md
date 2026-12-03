# Quick Start — Evaluator from Scratch (Recordings Mode)

A clean guide for trying the evaluator using real conversation recordings, with no agent API connection required.

---

## What you need

- The demo server running (port 8002 by default)
- A recording file — pick any from `samples/recordings/`:
  - `conversations.txt` — plain text, simplest format
  - `conversations.json` — JSON: each conversation is just a list of `{role, content}` messages
  - `conversations.jsonl` — JSON Lines, one message per line grouped by `conversation_id`
  - `conversations.csv` — CSV with `conversation_id, role, content` columns

**You don't need any special metadata.** The importer only requires a role (`user`/`assistant`) and the message text. Fields like `name`, `tags`, `goal`, and `success_criteria` are optional extras — if you don't provide them, the evaluator's LLM mapper extracts that meaning from the raw conversation text in the background after import.

---

## Step 1 — Start a clean run

1. Open the dashboard in your browser
2. Click **Import Recordings** (or go to Conversations in the nav)
3. Upload one of the sample files from `samples/recordings/`
4. Give it a tag (e.g. `trial-01`) — optional but helps filter later
5. The conversations will appear in the Conversations list

---

## Step 2 — Run an evaluation

1. Click **Evaluate** / the play button on the dashboard
2. In the Execute modal, choose **Recordings** as the source
3. Give the version a name (e.g. `v1-recordings-trial`)
4. Click **Start Evaluation**
5. The dashboard will show progress — it grades each conversation against your scenarios

> **No agent API key needed.** Recordings mode replays real conversations, so the evaluator judges what already happened rather than generating new responses.

---

## Step 3 — View results

Open the version from the dashboard to see:

- **Overall scores** — how the assistant performed across dimensions
- **Coverage panel** — which of your test scenarios were matched in the recordings
- **What we found** — headlines, watch-outs, and strengths
- **Individual conversations** — scores, flags, and stop reasons per conversation

If coverage is below 80%, a note will tell you which scenarios weren't matched. Use **Fill gaps with test cases** to run a targeted evaluation on only the missing scenarios.

---

## Generate Scenarios with AI — Field Reference

Use this as a template when filling in the "Generate scenarios with AI" form. Replace the bracketed values with details about your assistant.

```
About your assistant
────────────────────
[Describe what the assistant does and who it serves.]

Example:
  A customer support chatbot for an e-commerce store. It handles order
  tracking, returns, refunds, delivery changes, and general product
  questions. Users are online shoppers who may be frustrated or confused.

Categories to test
──────────────────
[List the topic areas you want scenarios for, one per line or comma-separated.]

Example:
  Order tracking
  Returns and refunds
  Delivery changes
  Billing issues
  Escalation / angry customers
  Product availability
  Policy questions

Scenarios per category
──────────────────────
[How many scenarios to generate per category. 3–5 is a good starting point.]

Example:  4

User traits (optional)
──────────────────────
[Describe the kinds of users the assistant talks to. This shapes how scenarios
are written — tone, assumed knowledge, emotional state, etc.]

Example:
  Mix of patient and impatient users. Some are first-time customers,
  others are regulars. Include a few edge cases: users who are upset,
  users with vague requests, non-native English speakers.

Language
────────
[The language scenarios should be written in.]

Example:  English
```

---

## Tips

- **Start small** — generate 3–4 categories with 3 scenarios each (12 total) before scaling up.
- **Be specific in "About"** — the more detail you give, the more realistic the scenarios.
- **Traits matter for edge cases** — mentioning "upset users" or "users with vague requests" gets you scenarios that test resilience, not just the happy path.
- **Iterate** — after your first evaluation, add new categories based on the watch-outs the evaluator flags.

---

## Sample "About" texts by assistant type

**E-commerce support**
> A support chatbot for an online clothing retailer. Handles order tracking, returns, sizing questions, promotions, and complaints. Users range from casual shoppers to frustrated customers expecting quick resolutions.

**SaaS onboarding assistant**
> An in-app assistant that helps new users set up their account, understand features, and troubleshoot common issues. Users are non-technical to semi-technical. Main goals are activating the core feature and completing the first meaningful action.

**Internal HR helpdesk**
> An HR chatbot for employees at a mid-sized company. Answers questions about leave policy, payroll, benefits, and onboarding steps. Users are employees who may not know the right terminology. Tone should be professional but approachable.

**Appointment booking bot**
> A scheduling assistant for a medical clinic. Books, reschedules, and cancels appointments. Users may be anxious or elderly. The assistant must be clear, patient, and always confirm key details (date, time, provider name).
