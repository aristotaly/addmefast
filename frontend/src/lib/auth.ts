export const auth = {
  getToken(): string | null {
    if (typeof window === "undefined") return null
    return localStorage.getItem("shopassist_token")
  },
  setToken(token: string) {
    localStorage.setItem("shopassist_token", token)
  },
  clear() {
    localStorage.removeItem("shopassist_token")
  },
}

