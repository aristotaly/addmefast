import Link from "next/link"

export default function HomePage() {
  return (
    <main className="mx-auto max-w-2xl p-8">
      <h1 className="text-2xl font-semibold">ShopAssist Autopilot</h1>
      <p className="mt-2 text-slate-600">
        MVP admin portal. Start by logging in, then create a store.
      </p>
      <div className="mt-6 flex gap-3">
        <Link className="rounded bg-slate-900 px-4 py-2 text-white" href="/login">
          Login / Register
        </Link>
        <Link className="rounded border border-slate-200 px-4 py-2" href="/stores">
          Stores
        </Link>
      </div>
    </main>
  )
}

