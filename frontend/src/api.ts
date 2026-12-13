import type { Health, RunEvent } from './types'

const BASE = import.meta.env.VITE_API_BASE ?? ''

/** POST and read the newline-delimited JSON stream, calling onEvent for each line. */
async function stream(path: string, body: unknown, onEvent: (e: RunEvent) => void): Promise<void> {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok || !res.body) {
    let detail = `${res.status} ${res.statusText}`
    try { detail = (await res.json()).detail ?? detail } catch { /* not JSON */ }
    throw new Error(detail)
  }
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buf = ''
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buf += decoder.decode(value, { stream: true })
    let nl: number
    while ((nl = buf.indexOf('\n')) >= 0) {
      const line = buf.slice(0, nl).trim()
      buf = buf.slice(nl + 1)
      if (line) onEvent(JSON.parse(line) as RunEvent)
    }
  }
  if (buf.trim()) onEvent(JSON.parse(buf) as RunEvent)
}

export const api = {
  start: (request: string, userId: string, requirePlanApproval: boolean, onEvent: (e: RunEvent) => void) =>
    stream('/api/runs', { request, user_id: userId, require_plan_approval: requirePlanApproval }, onEvent),
  resume: (threadId: string, value: unknown, onEvent: (e: RunEvent) => void) =>
    stream(`/api/runs/${threadId}/resume`, { value }, onEvent),
  health: async (): Promise<Health> =>
    (await fetch(`${BASE}/api/health`)).json(),
  preferences: async (userId: string): Promise<Record<string, string>> =>
    (await fetch(`${BASE}/api/preferences/${encodeURIComponent(userId)}`)).json(),
}
