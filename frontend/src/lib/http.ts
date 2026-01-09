import { env } from "@/lib/env"
import { auth } from "@/lib/auth"

export async function apiFetch<T>(
  path: string,
  init?: RequestInit & { json?: unknown }
): Promise<T> {
  const headers: Record<string, string> = {
    ...(init?.headers as Record<string, string>),
  }
  if (init?.json !== undefined) {
    headers["Content-Type"] = "application/json"
  }
  const token = auth.getToken()
  if (token) headers["Authorization"] = `Bearer ${token}`

  const res = await fetch(`${env.apiBaseUrl}${path}`, {
    ...init,
    headers,
    body: init?.json !== undefined ? JSON.stringify(init.json) : init?.body,
    cache: "no-store",
  })

  if (!res.ok) {
    const text = await res.text()
    throw new Error(`API ${res.status}: ${text}`)
  }
  return (await res.json()) as T
}

