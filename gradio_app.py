"""Gradio operations console for the card trip-protection adjudication service."""

import os
import uuid

import gradio as gr
import httpx

API_URL = os.getenv("AGENTIC_CARD_PROTECTION_API", "http://127.0.0.1:8000")


def api(method: str, path: str, payload: dict | None = None):
    response = httpx.request(method, f"{API_URL}{path}", json=payload, timeout=60)
    response.raise_for_status()
    return response.json()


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
        return "Enter a claim ID."
    from agent.main import run

    run(claim_id, str(uuid.uuid4()))
    return "Adjudication completed. Refresh the queue and claim detail."


def sign_off(claim_id: str, handler_id: str):
    if not claim_id or not handler_id:
        return "Enter both claim and handler IDs."
    api("POST", f"/api/claims/{claim_id}/sign-off", {"handler_id": handler_id})
    return "Payout exception approved and recorded. Refresh the claim detail."


with gr.Blocks(title="Card Trip Protection Operations Console") as demo:
    gr.Markdown("# Card Trip Protection Operations Console\nPolicy-grounded claim adjudication with auditable human approval gates.")
    refresh = gr.Button("Refresh queue")
    queue_table = gr.Dataframe(headers=["Claim ID", "Customer", "Status", "Summary", "Payout"], interactive=False)
    claim_id = gr.Textbox(label="Claim ID", placeholder="CLM-1001")
    with gr.Row():
        load = gr.Button("Load claim")
        run_button = gr.Button("Run adjudication", variant="primary")
    detail = gr.Markdown()
    audit = gr.Markdown()
    decision = gr.Markdown()
    message = gr.Markdown()
    handler_id = gr.Textbox(label="Handler ID for payout exception", placeholder="HND-1001")
    signoff = gr.Button("Approve exception")
    refresh.click(queue, outputs=queue_table)
    load.click(claim_detail, inputs=claim_id, outputs=[detail, audit, decision])
    run_button.click(run_claim, inputs=claim_id, outputs=message)
    signoff.click(sign_off, inputs=[claim_id, handler_id], outputs=message)
    demo.load(queue, outputs=queue_table)

if __name__ == "__main__":
    demo.launch()
