/**
 * ShopAssist Widget loader (MVP).
 *
 * Usage:
 *   <script src="https://cdn.yourapp.com/widget.js" data-store="STORE_KEY"></script>
 *
 * This script injects a fixed-position iframe pointing at:
 *   {API_BASE_URL}/widget/{storeKey}/embed
 */

function getCurrentScript(): HTMLScriptElement | null {
  // Most reliable way for embed scripts.
  return document.currentScript as HTMLScriptElement | null
}

function createButton(): HTMLButtonElement {
  const btn = document.createElement("button")
  btn.type = "button"
  btn.textContent = "Chat"
  btn.style.position = "fixed"
  btn.style.right = "16px"
  btn.style.bottom = "16px"
  btn.style.zIndex = "2147483647"
  btn.style.background = "#0f172a"
  btn.style.color = "white"
  btn.style.border = "0"
  btn.style.borderRadius = "999px"
  btn.style.padding = "10px 14px"
  btn.style.fontFamily = "ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Arial"
  btn.style.cursor = "pointer"
  return btn
}

function createIframe(url: string): HTMLIFrameElement {
  const iframe = document.createElement("iframe")
  iframe.src = url
  iframe.style.position = "fixed"
  iframe.style.right = "16px"
  iframe.style.bottom = "64px"
  iframe.style.width = "360px"
  iframe.style.height = "520px"
  iframe.style.border = "1px solid rgba(15,23,42,0.2)"
  iframe.style.borderRadius = "12px"
  iframe.style.boxShadow = "0 10px 30px rgba(15,23,42,0.15)"
  iframe.style.zIndex = "2147483647"
  iframe.style.background = "white"
  iframe.style.display = "none"
  iframe.setAttribute("title", "ShopAssist Chat")
  return iframe
}

function main() {
  const script = getCurrentScript()
  const storeKey = script?.dataset.store
  if (!storeKey) {
    // eslint-disable-next-line no-console
    console.warn("[ShopAssistWidget] Missing data-store attribute")
    return
  }

  const apiBase = script?.dataset.apiBaseUrl ?? "http://localhost:8000"
  const iframeUrl = `${apiBase.replace(/\\/$/, "")}/widget/${encodeURIComponent(storeKey)}/embed`

  const btn = createButton()
  const iframe = createIframe(iframeUrl)

  let open = false
  btn.addEventListener("click", () => {
    open = !open
    iframe.style.display = open ? "block" : "none"
    btn.textContent = open ? "Close" : "Chat"
  })

  document.body.appendChild(btn)
  document.body.appendChild(iframe)
}

main()

