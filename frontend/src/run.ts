// Client-side model of one agent run: the events it streamed and the stage each graph node belongs to.
import type { Brief, Interrupt, RunEvent } from './types'

export type Phase = 'running' | 'awaiting' | 'done' | 'error'

export interface LogEntry { at: number; node: string; message: string; tone?: 'pause' | 'answer' | 'error' }

export interface Run {
  id: string
  request: string
  reviewPlan: boolean
  startedAt: number
  endedAt?: number
  phase: Phase
  threadId: string | null
  log: LogEntry[]
  interrupt: Interrupt | null
  clarified: boolean
  brief: Brief | null
  markdown: string
  error: string | null
}

export const STAGES = [
  { key: 'understand', label: 'Understand' },
  { key: 'clarify', label: 'Clarify' },
  { key: 'plan', label: 'Plan' },
  { key: 'search', label: 'Search' },
  { key: 'analyse', label: 'Analyse' },
  { key: 'write', label: 'Write' },
] as const
export type StageKey = (typeof STAGES)[number]['key']

const NODE_STAGE: Record<string, StageKey> = {
  intake: 'understand',
  interpret_request: 'understand',
  ask_user: 'clarify',
  plan_search: 'plan',
  review_plan: 'plan',
  fetch_postings: 'search',
  broaden_search: 'search',
  analyse_batch: 'analyse',
  merge_analysis: 'analyse',
  write_brief: 'write',
}

export type StageStatus = 'pending' | 'active' | 'waiting' | 'done' | 'skipped' | 'failed'

export interface StageView { key: StageKey; label: string; status: StageStatus; detail: string; badge?: string }

/** One initial search plus at most two broadening retries (backend: max_broaden_retries = 2). */
export const MAX_SEARCH_ATTEMPTS = 3

const idx = (k: StageKey) => STAGES.findIndex(s => s.key === k)

/** Derive the stepper from the run's log. The furthest stage reached is the active one. */
export function stageViews(run: Run): StageView[] {
  let furthest = 0
  let broadens = 0
  const latest: Partial<Record<StageKey, string>> = {}
  for (const e of run.log) {
    if (e.node === 'broaden_search') broadens++
    const k = NODE_STAGE[e.node]
    if (!k) continue
    furthest = Math.max(furthest, idx(k))
    if (!e.tone || e.tone === 'answer') latest[k] = e.message
  }
  const waitingOn: StageKey | null = run.phase === 'awaiting' && run.interrupt
    ? (run.interrupt.type === 'clarification' ? 'clarify' : 'plan') : null
  if (waitingOn) furthest = Math.max(furthest, idx(waitingOn))

  return STAGES.map((s, i) => {
    let status: StageStatus
    let detail = latest[s.key] ?? ''
    if (run.phase === 'done') status = s.key === 'clarify' && !run.clarified ? 'skipped' : 'done'
    else if (s.key === waitingOn) status = 'waiting'
    else if (i < furthest) status = s.key === 'clarify' && !run.clarified ? 'skipped' : 'done'
    else if (i === furthest) status = run.phase === 'error' ? 'failed' : 'active'
    else status = 'pending'

    if (s.key === 'clarify') {
      if (status === 'skipped') detail = 'Not needed, the request was specific'
      else if (status === 'waiting') detail = 'Needs your answer'
      else if (status === 'done') detail = detail || 'Answers received'
    }
    if (s.key === 'plan' && status === 'waiting') detail = 'Waiting for your approval'
    let badge: string | undefined
    if (s.key === 'search' && broadens > 0) {
      badge = `Attempt ${broadens + 1} of ${MAX_SEARCH_ATTEMPTS}`
      if (status === 'active') detail = `Too few postings, so the search was widened. ${detail}`
    }
    if (status === 'failed') detail = run.error ?? 'Failed'
    return { key: s.key, label: s.label, status, detail, badge }
  })
}

export function newRun(request: string, reviewPlan: boolean): Run {
  return {
    id: crypto.randomUUID(), request, reviewPlan, startedAt: Date.now(), phase: 'running', threadId: null,
    log: [], interrupt: null, clarified: false, brief: null, markdown: '', error: null,
  }
}

/** Pure reducer: fold one streamed event into the run. */
export function applyEvent(run: Run, e: RunEvent): Run {
  const at = Date.now()
  switch (e.event) {
    case 'started':
      return { ...run, threadId: e.thread_id }
    case 'progress':
      return { ...run, log: [...run.log, { at, node: e.node, message: e.message }] }
    case 'awaiting_input': {
      const pause = e.interrupt.type === 'clarification'
        ? { node: 'ask_user', message: `Paused with ${e.interrupt.questions.length} question${e.interrupt.questions.length === 1 ? '' : 's'}` }
        : { node: 'review_plan', message: 'Paused for search plan review' }
      return {
        ...run, phase: 'awaiting', threadId: e.thread_id, interrupt: e.interrupt,
        clarified: run.clarified || e.interrupt.type === 'clarification',
        log: [...run.log, { at, ...pause, tone: 'pause' }],
      }
    }
    case 'complete':
      return { ...run, phase: 'done', endedAt: at, brief: e.brief, markdown: e.markdown, interrupt: null }
    case 'error':
    case 'unknown':
      return { ...run, phase: 'error', endedAt: at, error: e.message, log: [...run.log, { at, node: 'error', message: e.message, tone: 'error' }] }
  }
}

export const elapsed = (from: number, to: number) => {
  const s = Math.max(0, Math.round((to - from) / 1000))
  return s < 60 ? `${s}s` : `${Math.floor(s / 60)}m ${String(s % 60).padStart(2, '0')}s`
}
