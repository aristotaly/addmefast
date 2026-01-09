 "use client"

import * as React from "react"
import { useRouter } from "next/navigation"
import { apiFetch } from "@/lib/http"
import { auth } from "@/lib/auth"

type TokenResponse = { access_token: string; token_type: string }

export default function LoginPage() {
  const router = useRouter()
  const [email, setEmail] = React.useState("")
  const [password, setPassword] = React.useState("")
  const [mode, setMode] = React.useState<"login" | "register">("login")
  const [error, setError] = React.useState<string | null>(null)
  const [loading, setLoading] = React.useState(false)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      if (mode === "register") {
        await apiFetch("/auth/register", { method: "POST", json: { email, password } })
      }
      const token = await apiFetch<TokenResponse>("/auth/login", {
        method: "POST",
        json: { email, password },
      })
      auth.setToken(token.access_token)
      router.push("/stores")
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error")
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="mx-auto max-w-md p-8">
      <h1 className="text-2xl font-semibold">Admin Login</h1>
      <p className="mt-2 text-sm text-slate-600">
        Draft-only mode is default. Auto-send can be enabled later per store.
      </p>

      <div className="mt-6 flex gap-2">
        <button
          className={`rounded px-3 py-2 text-sm ${mode === "login" ? "bg-slate-900 text-white" : "border border-slate-200"}`}
          onClick={() => setMode("login")}
          type="button"
        >
          Login
        </button>
        <button
          className={`rounded px-3 py-2 text-sm ${mode === "register" ? "bg-slate-900 text-white" : "border border-slate-200"}`}
          onClick={() => setMode("register")}
          type="button"
        >
          Register
        </button>
      </div>

      <form className="mt-6 space-y-3" onSubmit={submit}>
        <div>
          <label className="text-sm font-medium">Email</label>
          <input
            className="mt-1 w-full rounded border border-slate-200 px-3 py-2"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            type="email"
            required
          />
        </div>
        <div>
          <label className="text-sm font-medium">Password</label>
          <input
            className="mt-1 w-full rounded border border-slate-200 px-3 py-2"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            type="password"
            required
            minLength={8}
          />
        </div>

        {error ? <p className="text-sm text-red-600">{error}</p> : null}

        <button
          className="w-full rounded bg-slate-900 px-4 py-2 text-white disabled:opacity-50"
          disabled={loading}
          type="submit"
        >
          {loading ? "Working..." : mode === "login" ? "Login" : "Register + Login"}
        </button>
      </form>
    </main>
  )
}

