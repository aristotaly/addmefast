 "use client"

import * as React from "react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { apiFetch } from "@/lib/http"

type Doc = {
  id: string
  store_id: string
  source_type: string
  title: string
  content: string
  version: number
  created_at: string
}

export default function KnowledgePage() {
  const params = useSearchParams()
  const storeId = params.get("store")
  const qc = useQueryClient()

  const [title, setTitle] = React.useState("")
  const [content, setContent] = React.useState("")
  const [err, setErr] = React.useState<string | null>(null)
  const [status, setStatus] = React.useState<string | null>(null)

  const docsQuery = useQuery({
    queryKey: ["knowledgeDocs", storeId],
    enabled: !!storeId,
    queryFn: () => apiFetch<Doc[]>(`/stores/${storeId}/knowledge/docs`),
  })

  async function addDoc(e: React.FormEvent) {
    e.preventDefault()
    if (!storeId) return
    setErr(null)
    setStatus(null)
    try {
      await apiFetch(`/stores/${storeId}/knowledge/docs`, {
        method: "POST",
        json: { source_type: "faq", title, content },
      })
      setTitle("")
      setContent("")
      await qc.invalidateQueries({ queryKey: ["knowledgeDocs", storeId] })
      setStatus("Saved. Reindex to apply.")
    } catch (e2) {
      setErr(e2 instanceof Error ? e2.message : "Unknown error")
    }
  }

  async function reindex() {
    if (!storeId) return
    setErr(null)
    setStatus("Reindexing...")
    try {
      const resp = await apiFetch<{ chunks_indexed: number }>(`/stores/${storeId}/knowledge/reindex`, {
        method: "POST",
      })
      setStatus(`Reindexed: ${resp.chunks_indexed} chunks.`)
    } catch (e2) {
      setErr(e2 instanceof Error ? e2.message : "Unknown error")
      setStatus(null)
    }
  }

  return (
    <main className="mx-auto max-w-3xl p-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Knowledge</h1>
        <Link className="rounded border border-slate-200 px-3 py-2 text-sm" href="/stores">
          Back
        </Link>
      </div>

      {!storeId ? <p className="mt-6 text-red-600">Missing store id.</p> : null}

      <div className="mt-6 flex items-center gap-3">
        <button className="rounded bg-slate-900 px-4 py-2 text-white" onClick={reindex} type="button">
          Rebuild index
        </button>
        {status ? <span className="text-sm text-slate-600">{status}</span> : null}
      </div>
      {err ? <p className="mt-2 text-sm text-red-600">{err}</p> : null}

      <form className="mt-6 rounded border border-slate-200 p-4" onSubmit={addDoc}>
        <div className="font-medium">Add FAQ / snippet (markdown)</div>
        <div className="mt-3">
          <label className="text-sm font-medium">Title</label>
          <input
            className="mt-1 w-full rounded border border-slate-200 px-3 py-2"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            required
          />
        </div>
        <div className="mt-3">
          <label className="text-sm font-medium">Content</label>
          <textarea
            className="mt-1 w-full rounded border border-slate-200 px-3 py-2"
            rows={8}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="## Refund Policy\n\nWe accept returns within 30 days..."
            required
          />
        </div>
        <button className="mt-3 rounded bg-slate-900 px-4 py-2 text-white" type="submit">
          Save
        </button>
      </form>

      <div className="mt-6">
        <h2 className="font-medium">Documents</h2>
        {docsQuery.isLoading ? <p className="mt-2">Loading...</p> : null}
        {docsQuery.error ? (
          <p className="mt-2 text-red-600">{(docsQuery.error as Error).message}</p>
        ) : null}
        <ul className="mt-3 space-y-2">
          {(docsQuery.data ?? []).map((d) => (
            <li key={d.id} className="rounded border border-slate-200 p-4">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <div className="font-medium">{d.title}</div>
                  <div className="text-sm text-slate-600">
                    {d.source_type} · v{d.version} · {new Date(d.created_at).toLocaleString()}
                  </div>
                </div>
                <div className="text-xs text-slate-500">id: {d.id}</div>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </main>
  )
}

