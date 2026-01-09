 "use client"

import * as React from "react"
import Link from "next/link"
import { useParams, useSearchParams } from "next/navigation"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { apiFetch } from "@/lib/http"

type Message = {
  id: string
  ticket_id: string
  sender_type: string
  content: string
  created_at: string
  metadata_json: Record<string, unknown>
}

type TicketDetail = {
  ticket: {
    id: string
    store_id: string
    status: string
    channel: string
    subject: string | null
    risk_flag: boolean
    risk_reason: string | null
    created_at: string
    updated_at: string
  }
  messages: Message[]
}

export default function TicketDetailPage() {
  const qc = useQueryClient()
  const params = useParams<{ ticketId: string }>()
  const search = useSearchParams()
  const storeId = search.get("store")
  const ticketId = params.ticketId

  const [reply, setReply] = React.useState("")
  const [err, setErr] = React.useState<string | null>(null)

  const ticketQuery = useQuery({
    queryKey: ["ticket", ticketId],
    queryFn: () => apiFetch<TicketDetail>(`/tickets/${ticketId}`),
  })

  async function sendAdminMessage(e: React.FormEvent) {
    e.preventDefault()
    setErr(null)
    try {
      await apiFetch(`/tickets/${ticketId}/messages`, {
        method: "POST",
        json: { sender_type: "admin", content: reply, metadata_json: {} },
      })
      setReply("")
      await qc.invalidateQueries({ queryKey: ["ticket", ticketId] })
    } catch (e2) {
      setErr(e2 instanceof Error ? e2.message : "Unknown error")
    }
  }

  return (
    <main className="mx-auto max-w-3xl p-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Ticket</h1>
        <Link className="rounded border border-slate-200 px-3 py-2 text-sm" href={`/tickets?store=${storeId ?? ""}`}>
          Back
        </Link>
      </div>

      {ticketQuery.isLoading ? <p className="mt-6">Loading...</p> : null}
      {ticketQuery.error ? (
        <p className="mt-6 text-red-600">{(ticketQuery.error as Error).message}</p>
      ) : null}

      {ticketQuery.data ? (
        <>
          <div className="mt-6 rounded border border-slate-200 p-4">
            <div className="font-medium">{ticketQuery.data.ticket.subject ?? "(no subject)"}</div>
            <div className="text-sm text-slate-600">
              {ticketQuery.data.ticket.channel} · {ticketQuery.data.ticket.status}
            </div>
            {ticketQuery.data.ticket.risk_flag ? (
              <div className="mt-2 text-sm text-red-700">
                Risk: {ticketQuery.data.ticket.risk_reason ?? "flagged"}
              </div>
            ) : null}
          </div>

          <div className="mt-6 space-y-3">
            {ticketQuery.data.messages.map((m) => (
              <div key={m.id} className="rounded border border-slate-200 p-3">
                <div className="text-xs text-slate-500">
                  {m.sender_type} · {new Date(m.created_at).toLocaleString()}
                </div>
                <div className="mt-1 whitespace-pre-wrap">{m.content}</div>
              </div>
            ))}
          </div>

          <form className="mt-6 rounded border border-slate-200 p-4" onSubmit={sendAdminMessage}>
            <div className="font-medium">Add admin note / reply</div>
            <textarea
              className="mt-2 w-full rounded border border-slate-200 px-3 py-2"
              rows={4}
              value={reply}
              onChange={(e) => setReply(e.target.value)}
              placeholder="Type a message..."
            />
            {err ? <p className="mt-2 text-sm text-red-600">{err}</p> : null}
            <button className="mt-3 rounded bg-slate-900 px-4 py-2 text-white" type="submit">
              Save message
            </button>
          </form>
        </>
      ) : null}
    </main>
  )
}

