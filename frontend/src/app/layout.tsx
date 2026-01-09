import "./globals.css"
import type { Metadata } from "next"
import { ReactQueryProvider } from "@/lib/react-query"

export const metadata: Metadata = {
  title: "ShopAssist Autopilot (Admin)",
  description: "Admin dashboard for ShopAssist Autopilot",
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <ReactQueryProvider>{children}</ReactQueryProvider>
      </body>
    </html>
  )
}

