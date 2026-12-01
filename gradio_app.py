"""Gradio operations console for the card trip-protection adjudication service."""

import os
import uuid

import gradio as gr
import httpx
from dotenv import load_dotenv, set_key

load_dotenv()
API_URL = os.getenv("AGENTIC_CARD_PROTECTION_API", "http://127.0.0.1:8000")
KEY_CONFIGURED = bool(os.getenv("OPENROUTER_API_KEY"))


def api(method: str, path: str, payload: dict | None = None):
    response = httpx.request(method, f"{API_URL}{path}", json=payload, timeout=60)
    response.raise_for_status()
    return response.json()


def save_openrouter_key(key: str):
    """Persist the provider key only in the local, ignored .env file."""
    key = key.strip()
    if not key:
        return "⚠️ Enter an OpenRouter key first."
    set_key(".env", "OPENROUTER_API_KEY", key)
    os.environ["OPENROUTER_API_KEY"] = key
    return "✅ Local key detected and saved in .env. It is not displayed or committed."


def clear_openrouter_key():
    """Clear the in-memory key without deleting the local .env value."""
    os.environ.pop("OPENROUTER_API_KEY", None)
    return "ℹ️ Key cleared from this running process. The local .env file was unchanged."


def queue():
    claims = api("GET", "/api/claims")
    return [[c["claim_id"], c["customer_name"], c["status"], c["summary"], c["payout"]] for c in claims]


def claim_detail(claim_id: str):
    if not claim_id:
        return "Select a claim ID first.", "", ""
    claim = api("GET", f"/api/claims/{claim_id}")
    steps = api("GET", f"/api/claims/{claim_id}/steps")
    detail = (
        f"### {claim['claim_id']} — {claim['customer_name']}\n\n"
        f"**Status:** {claim['status']}  \n**Type:** {claim['claim_type']}  \n"
        f"**Incident:** {claim['incident_date']} at {claim['incident_location']}  \n"
        f"**Amount claimed:** ${claim['amount_claimed']:,.2f}\n\n{claim['story']}"
    )
    audit = "\n".join(f"- `{s['kind']}` {s['content']}" for s in steps) or "No workflow steps yet."
    decision = claim["decision"] or {}
    decision_text = (
        f"**Decision:** {decision.get('decision', 'pending')}  \n"
        f"**Payout:** ${decision.get('payout', 0):,.2f}  \n{decision.get('reason', '')}"
    )
    return detail, audit, decision_text


def run_claim(claim_id: str):
    if not claim_id:
        return "⚠️ Enter a claim ID first."
    try:
        from agent.main import run

        run(claim_id, str(uuid.uuid4()))
        return "✅ Adjudication completed. Click Load claim to view the audit trail."
    except Exception as error:
        try:
            api("POST", f"/api/claims/{claim_id}/reset")
        except Exception:
            pass
        return f"❌ Adjudication stopped: {error}. The claim was reset so you can try again."


def reset_demo():
    try:
        api("POST", "/api/demo/reset")
        return queue(), "✅ Demo reset. Choose a claim and click Load claim to start again.", "", "", "", ""
    except Exception as error:
        return queue(), f"❌ Reset failed: {error}", "", "", "", ""


def restart_claim(claim_id: str):
    if not claim_id:
        return "⚠️ Enter a claim ID first."
    try:
        api("POST", f"/api/claims/{claim_id}/reset")
        return "✅ Claim restarted. Click Load claim, then Run adjudication."
    except Exception as error:
        return f"❌ Could not restart claim: {error}"


def sign_off(claim_id: str, handler_id: str):
    if not claim_id or not handler_id:
        return "⚠️ Enter both claim and handler IDs."
    try:
        claim = api("GET", f"/api/claims/{claim_id}")
        if claim["status"] != "waiting_for_sign_off":
            return (
                f"ℹ️ This claim is currently `{claim['status']}`. "
                "Run adjudication first; approval is available only when the claim "
                "is waiting for sign-off."
            )
        api("POST", f"/api/claims/{claim_id}/sign-off", {"handler_id": handler_id})
        return "✅ Payout exception approved and recorded. Click Load claim to refresh."
    except httpx.HTTPStatusError as error:
        detail = error.response.json().get("detail", "The approval request was rejected.")
        return f"❌ {detail}"
    except Exception as error:
        return f"❌ Approval could not finish: {error}. Check the claim status and handler ID."


with gr.Blocks(title="Card Trip Protection Operations Console") as demo:
    gr.Markdown("# Card Trip Protection Operations Console\nPolicy-grounded claim adjudication with auditable human approval gates.\n\n**How to test:** Load a claim → Run adjudication → inspect the result. Use **Human approval (HITL)** only when the claim says `waiting_for_sign_off`. Valid handler IDs include `HND-01` and `HND-02`.")
    with gr.Accordion("🔐 First-run setup: save OpenRouter key locally", open=not KEY_CONFIGURED, visible=not KEY_CONFIGURED) as key_panel:
        gr.Markdown("Your key is masked and saved only to `.env` in this local checkout. It is never shown in the UI or committed to Git.")
        with gr.Row():
            openrouter_key = gr.Textbox(label="OpenRouter API key", placeholder="sk-or-v1-…", type="password")
            save_key = gr.Button("Save key locally", variant="primary")
            clear_key = gr.Button("Clear from memory")
        key_status = gr.Markdown("✅ A local OpenRouter key is configured." if KEY_CONFIGURED else "")
        save_key.click(save_openrouter_key, inputs=openrouter_key, outputs=key_status).then(lambda: gr.update(visible=False), outputs=key_panel)
        clear_key.click(clear_openrouter_key, outputs=key_status)
    with gr.Row():
        refresh = gr.Button("Refresh queue")
        reset = gr.Button("Reset demo data", variant="secondary")
    queue_table = gr.Dataframe(headers=["Claim ID", "Customer", "Status", "Summary", "Payout"], interactive=False)
    claim_id = gr.Textbox(label="Claim ID", placeholder="CLM-1001")
    with gr.Row():
        load = gr.Button("Load claim")
        restart = gr.Button("Restart selected claim")
        run_button = gr.Button("Run Agentic AI adjudication", variant="primary")
    detail = gr.Markdown()
    audit = gr.Markdown()
    decision = gr.Markdown()
    message = gr.Markdown()
    handler_id = gr.Textbox(label="Handler ID for payout exception", placeholder="HND-01")
    signoff = gr.Button("Human approval (HITL)")
    reset.click(reset_demo, outputs=[queue_table, message, detail, audit, decision, claim_id])
    restart.click(restart_claim, inputs=claim_id, outputs=message)
    refresh.click(queue, outputs=queue_table)
    load.click(claim_detail, inputs=claim_id, outputs=[detail, audit, decision])
    run_button.click(run_claim, inputs=claim_id, outputs=message)
    signoff.click(sign_off, inputs=[claim_id, handler_id], outputs=message)
    demo.load(queue, outputs=queue_table)
    # Keep the queue and selected claim synchronized while the agent works.
    live_refresh = gr.Timer(2.0)
    live_refresh.tick(queue, outputs=queue_table)
    live_refresh.tick(claim_detail, inputs=claim_id, outputs=[detail, audit, decision])

if __name__ == "__main__":
    demo.queue(default_concurrency_limit=4).launch()
