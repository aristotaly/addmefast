 "use client"

import * as React from "react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { useQuery } from "@tanstack/react-query"
import { apiFetch } from "@/lib/http"

type Ticket = {
  id: string
  store_id: string
  customer_id: string | null
  channel: string
  status: string
  priority: number
  subject: string | null
  risk_flag: boolean
  risk_reason: string | null
  created_at: string
  updated_at: string
}

export default function TicketsPage() {
  const params = useSearchParams()
  const storeId = params.get("store")

  const ticketsQuery = useQuery({
    queryKey: ["tickets", storeId],
    enabled: !!storeId,
    queryFn: () => apiFetch<Ticket[]>(`/stores/${storeId}/tickets`),
  })

  return (
    <main className="mx-auto max-w-3xl p-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Tickets</h1>
        <Link className="rounded border border-slate-200 px-3 py-2 text-sm" href="/stores">
          Back to stores
        </Link>
      </div>

      {!storeId ? (
        <p className="mt-6 text-red-600">Missing store id.</p>
      ) : (
        <div className="mt-6">
          {ticketsQuery.isLoading ? <p>Loading...</p> : null}
          {ticketsQuery.error ? (
            <p className="text-red-600">{(ticketsQuery.error as Error).message}</p>
          ) : null}
          <ul className="mt-3 space-y-2">
            {(ticketsQuery.data ?? []).map((t) => (
              <li key={t.id} className="rounded border border-slate-200 p-4">
                <div className="flex items-center justify-between gap-4">
                  <div>
                    <div className="font-medium">{t.subject ?? "(no subject)"}</div>
                    <div className="text-sm text-slate-600">
                      {t.channel} · {t.status} · updated {new Date(t.updated_at).toLocaleString()}
                    </div>
                    {t.risk_flag ? (
                      <div className="mt-1 text-sm text-red-700">
                        Risk: {t.risk_reason ?? "flagged"}
                      </div>
                    ) : null}
                  </div>
                  <Link
                    className="rounded bg-slate-900 px-3 py-2 text-sm text-white"
                    href={`/tickets/${t.id}?store=${storeId}`}
                  >
                    Open
                  </Link>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </main>
  )
}

