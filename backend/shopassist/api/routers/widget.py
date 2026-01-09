from __future__ import annotations

import uuid

from fastapi import APIRouter, Body, Depends, HTTPException, status
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.db.models import Customer, Message, SenderType, Store, Ticket, TicketChannel
from shopassist.db.session import db_session
from shopassist.tickets.agent_orchestrator import run_agent_for_ticket

router = APIRouter()


async def _get_store_by_key(session: AsyncSession, *, store_key: str) -> Store:
    store = (await session.execute(select(Store).where(Store.store_key == store_key))).scalar_one_or_none()
    if store is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    return store


@router.get("/widget/{store_key}/embed", response_class=HTMLResponse)
async def widget_embed(store_key: str) -> HTMLResponse:
    # Minimal iframe UI (no framework). Calls widget APIs below.
    html = f"""<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>ShopAssist</title>
    <style>
      body {{ font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Arial; margin: 0; }}
      .wrap {{ display: flex; flex-direction: column; height: 100vh; }}
      header {{ padding: 10px 12px; border-bottom: 1px solid #e2e8f0; background: #fff; }}
      header .title {{ font-weight: 600; }}
      #messages {{ flex: 1; overflow: auto; padding: 12px; background: #f8fafc; }}
      .msg {{ margin: 0 0 10px 0; padding: 10px 12px; border-radius: 10px; max-width: 90%; white-space: pre-wrap; }}
      .me {{ background: #0f172a; color: white; margin-left: auto; }}
      .bot {{ background: white; border: 1px solid #e2e8f0; }}
      footer {{ padding: 10px; border-top: 1px solid #e2e8f0; background: #fff; }}
      input {{ width: 100%; padding: 10px 12px; border: 1px solid #e2e8f0; border-radius: 10px; }}
      .hint {{ font-size: 12px; color: #64748b; margin-top: 6px; }}
    </style>
  </head>
  <body>
    <div class="wrap">
      <header>
        <div class="title">ShopAssist</div>
        <div class="hint">We may use your order info to help (email + order number).</div>
      </header>
      <div id="messages"></div>
      <footer>
        <form id="form">
          <input id="input" placeholder="Ask a question..." autocomplete="off" />
        </form>
      </footer>
    </div>
    <script>
      const STORE_KEY = {store_key!r};
      const API_BASE = window.location.origin;
      const LS_KEY = "shopassist_widget_ticket_" + STORE_KEY;

      function el(tag, cls, text) {{
        const d = document.createElement(tag);
        if (cls) d.className = cls;
        if (text) d.textContent = text;
        return d;
      }}
      function addMsg(kind, text) {{
        const msg = el("div", "msg " + kind, text);
        document.getElementById("messages").appendChild(msg);
        document.getElementById("messages").scrollTop = 999999;
      }}

      async function api(path, body) {{
        const res = await fetch(API_BASE + path, {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify(body),
        }});
        if (!res.ok) throw new Error(await res.text());
        return await res.json();
      }}

      async function ensureTicket() {{
        let ticketId = localStorage.getItem(LS_KEY);
        if (ticketId) return ticketId;
        const sess = await api(`/widget/${{encodeURIComponent(STORE_KEY)}}/session`, {{}});
        ticketId = sess.ticket_id;
        localStorage.setItem(LS_KEY, ticketId);
        return ticketId;
      }}

      (async () => {{
        addMsg("bot", "Hi! I’m ShopAssist. How can I help today?");
        const ticketId = await ensureTicket();
        console.log("ticketId", ticketId);
      }})().catch((e) => addMsg("bot", "Widget error: " + e.message));

      document.getElementById("form").addEventListener("submit", async (e) => {{
        e.preventDefault();
        const input = document.getElementById("input");
        const text = (input.value || "").trim();
        if (!text) return;
        input.value = "";
        addMsg("me", text);
        try {{
          const ticketId = await ensureTicket();
          const resp = await api(`/widget/${{encodeURIComponent(STORE_KEY)}}/message`, {{
            ticket_id: ticketId,
            message: text
          }});
          addMsg("bot", resp.reply);
        }} catch (err) {{
          addMsg("bot", "Sorry — something went wrong. " + (err.message || err));
        }}
      }});
    </script>
  </body>
</html>"""
    return HTMLResponse(content=html)


@router.post("/widget/{store_key}/session")
async def widget_session(
    store_key: str,
    body: dict = Body(default_factory=dict),
    session: AsyncSession = Depends(db_session),
) -> dict:
    store = await _get_store_by_key(session, store_key=store_key)
    customer_email = body.get("email")
    customer_name = body.get("name")

    customer_id = None
    if customer_email:
        customer = (
            await session.execute(select(Customer).where(Customer.store_id == store.id, Customer.email == customer_email))
        ).scalar_one_or_none()
        if customer is None:
            customer = Customer(store_id=store.id, email=customer_email, name=customer_name)
            session.add(customer)
            await session.flush()
        customer_id = customer.id

    ticket = Ticket(store_id=store.id, customer_id=customer_id, channel=TicketChannel.chat, subject="Chat")
    session.add(ticket)
    await session.commit()
    return {"ticket_id": str(ticket.id)}


@router.post("/widget/{store_key}/message")
async def widget_message(
    store_key: str,
    body: dict = Body(...),
    session: AsyncSession = Depends(db_session),
) -> dict:
    store = await _get_store_by_key(session, store_key=store_key)
    ticket_id = body.get("ticket_id")
    message = body.get("message")
    if not ticket_id or not message:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ticket_id and message required")
    try:
        tid = uuid.UUID(str(ticket_id))
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid ticket_id")

    ticket = (await session.execute(select(Ticket).where(Ticket.id == tid))).scalar_one_or_none()
    if ticket is None or ticket.store_id != store.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ticket not found")

    session.add(Message(ticket_id=tid, sender_type=SenderType.customer, content=str(message), metadata_json={}))
    await session.commit()

    result = await run_agent_for_ticket(session, ticket_id=tid, customer_message=str(message))
    return {
        "reply": result.output.customer_message,
        "escalate": result.output.escalate,
        "confidence": result.output.confidence,
      }

