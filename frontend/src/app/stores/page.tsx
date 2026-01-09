 "use client"

import * as React from "react"
import Link from "next/link"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { apiFetch } from "@/lib/http"
import { auth } from "@/lib/auth"

type Store = {
  id: string
  owner_user_id: string
  name: string
  domain: string | null
  store_key: string
  created_at: string
}

export default function StoresPage() {
  const qc = useQueryClient()
  const [name, setName] = React.useState("")
  const [domain, setDomain] = React.useState("")
  const [error, setError] = React.useState<string | null>(null)

  const storesQuery = useQuery({
    queryKey: ["stores"],
    queryFn: () => apiFetch<Store[]>("/stores"),
  })

  async function createStore(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    try {
      await apiFetch("/stores", {
        method: "POST",
        json: { name, domain: domain.trim() ? domain.trim() : null },
      })
      setName("")
      setDomain("")
      await qc.invalidateQueries({ queryKey: ["stores"] })
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error")
    }
  }

  return (
    <main className="mx-auto max-w-3xl p-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Stores</h1>
        <button
          className="rounded border border-slate-200 px-3 py-2 text-sm"
          onClick={() => {
            auth.clear()
            window.location.href = "/login"
          }}
        >
          Logout
        </button>
      </div>

      <form className="mt-6 rounded border border-slate-200 p-4" onSubmit={createStore}>
        <h2 className="font-medium">Create store</h2>
        <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
          <div>
            <label className="text-sm font-medium">Name</label>
            <input
              className="mt-1 w-full rounded border border-slate-200 px-3 py-2"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="text-sm font-medium">Domain (optional)</label>
            <input
              className="mt-1 w-full rounded border border-slate-200 px-3 py-2"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              placeholder="example.myshopify.com"
            />
          </div>
        </div>
        {error ? <p className="mt-3 text-sm text-red-600">{error}</p> : null}
        <button className="mt-3 rounded bg-slate-900 px-4 py-2 text-white" type="submit">
          Create
        </button>
      </form>

      <div className="mt-6">
        {storesQuery.isLoading ? <p>Loading...</p> : null}
        {storesQuery.error ? (
          <p className="text-red-600">{(storesQuery.error as Error).message}</p>
        ) : null}
        <ul className="mt-3 space-y-2">
          {(storesQuery.data ?? []).map((s) => (
            <li key={s.id} className="rounded border border-slate-200 p-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="font-medium">{s.name}</div>
                  <div className="text-sm text-slate-600">
                    Domain: {s.domain ?? "—"} · Store key: <code>{s.store_key}</code>
                  </div>
                </div>
                <div className="flex gap-2">
                  <Link className="rounded border border-slate-200 px-3 py-2 text-sm" href={`/tickets?store=${s.id}`}>
                    Tickets
                  </Link>
                  <Link className="rounded border border-slate-200 px-3 py-2 text-sm" href={`/stores/knowledge?store=${s.id}`}>
                    Knowledge
                  </Link>
                </div>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </main>
  )
}

