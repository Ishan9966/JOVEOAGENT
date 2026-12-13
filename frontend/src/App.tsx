import { Check, ChevronDown, CircleAlert, Copy, Download, Menu, RotateCcw } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'
import { BriefView } from './components/BriefView'
import { Composer } from './components/Composer'
import { ClarifyForm, PlanReviewForm } from './components/PauseForms'
import { RunPanel } from './components/RunPanel'
import { Sidebar } from './components/Sidebar'
import { applyEvent, newRun, type Run } from './run'
import type { Brief, Health, RunEvent } from './types'

const USER_KEY = 'scout.user'

function download(name: string, text: string, type: string) {
  const url = URL.createObjectURL(new Blob([text], { type }))
  const a = Object.assign(document.createElement('a'), { href: url, download: name })
  a.click()
  URL.revokeObjectURL(url)
}
const slug = (b: Brief) => `${b.role}-${b.location}`.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')

export default function App() {
  const [runs, setRuns] = useState<Run[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [health, setHealth] = useState<Health | null>(null)
  const [healthError, setHealthError] = useState(false)
  const [userId, setUserId] = useState(() => localStorage.getItem(USER_KEY) || 'csm-demo')
  const [prefs, setPrefs] = useState<Record<string, string>>({})
  const [navOpen, setNavOpen] = useState(false)
  const [copied, setCopied] = useState(false)
  const [narrow, setNarrow] = useState(() => window.matchMedia('(max-width: 860px)').matches)
  useEffect(() => {
    const mq = window.matchMedia('(max-width: 860px)')
    const on = () => setNarrow(mq.matches)
    mq.addEventListener('change', on)
    return () => mq.removeEventListener('change', on)
  }, [])

  const active = runs.find(r => r.id === activeId) ?? null
  const anyLive = runs.some(r => r.phase === 'running' || r.phase === 'awaiting')
  const doneCount = runs.filter(r => r.phase === 'done').length

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealthError(true))
  }, [])
  useEffect(() => {
    if (!navOpen) return
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setNavOpen(false) }
    const wide = window.matchMedia('(min-width: 861px)')
    const onWide = () => { if (wide.matches) setNavOpen(false) }
    window.addEventListener('keydown', onKey)
    wide.addEventListener('change', onWide)
    return () => { window.removeEventListener('keydown', onKey); wide.removeEventListener('change', onWide) }
  }, [navOpen])
  useEffect(() => {
    localStorage.setItem(USER_KEY, userId)
    api.preferences(userId).then(setPrefs).catch(() => setPrefs({}))
  }, [userId, doneCount])

  const update = useCallback((id: string, f: (r: Run) => Run) => setRuns(rs => rs.map(r => (r.id === id ? f(r) : r))), [])
  const handler = useCallback((id: string) => (e: RunEvent) => update(id, r => applyEvent(r, e)), [update])
  const fail = useCallback((id: string) => (err: unknown) =>
    update(id, r => applyEvent(r, { event: 'error', message: err instanceof Error ? err.message : String(err) })), [update])

  const start = (request: string, reviewPlan: boolean) => {
    const run = newRun(request, reviewPlan)
    setRuns(rs => [run, ...rs])
    setActiveId(run.id)
    api.start(request, userId, reviewPlan, handler(run.id)).catch(fail(run.id))
  }

  const resume = (run: Run, value: unknown, summary: string) => {
    if (!run.threadId) return
    update(run.id, r => ({
      ...r, phase: 'running', interrupt: null,
      log: [...r.log, { at: Date.now(), node: r.interrupt?.type === 'plan_review' ? 'review_plan' : 'ask_user', message: `You answered: ${summary}`, tone: 'answer' }],
    }))
    api.resume(run.threadId, value, handler(run.id)).catch(fail(run.id))
  }

  const select = (id: string | null) => { setActiveId(id); setNavOpen(false) }
  const problem = healthError
    ? 'The API is not reachable. Start it with: cd backend && uvicorn app.api:app --port 8000'
    : health?.config_problems.length ? `${health.config_problems.join(' ')} Copy .env.example to .env, add your keys and restart the API.` : null
  const demo = !!health?.demo
  const title = active ? (active.brief ? `${active.brief.role}, ${active.brief.location}` : active.request) : 'New brief'

  return (
    <div className="app">
      <Sidebar runs={runs} activeId={activeId} onSelect={select} health={health} healthError={healthError}
        userId={userId} onUserId={setUserId} prefs={prefs} locked={anyLive} open={navOpen} hidden={narrow && !navOpen} onClose={() => setNavOpen(false)} />
      {navOpen && <div className="scrim" onClick={() => setNavOpen(false)} aria-hidden="true" />}

      <div className="main">
        <header className="topbar">
          <button className="icon-btn menu-btn" onClick={() => setNavOpen(true)} aria-label="Open menu"><Menu size={18} /></button>
          <h1 className="topbar-title" title={title}>{title}</h1>
          {active?.brief && <ExportActions brief={active.brief} markdown={active.markdown} copied={copied}
            onCopy={() => { navigator.clipboard.writeText(active.markdown); setCopied(true); setTimeout(() => setCopied(false), 1600) }} />}
        </header>

        {!active ? (
          <Composer disabled={!!problem || !health} problem={problem} onSubmit={start} />
        ) : (
          <div className="workspace">
            <div className="doc">
              <RunBody run={active} demo={demo} onResume={resume} onRetry={() => start(active.request, active.reviewPlan)} />
            </div>
            <RunPanel run={active} />
          </div>
        )}
      </div>
    </div>
  )
}

function ExportActions({ brief, markdown, copied, onCopy }: { brief: Brief; markdown: string; copied: boolean; onCopy: () => void }) {
  const md = () => download(`${slug(brief)}.md`, markdown, 'text/markdown')
  const json = () => download(`${slug(brief)}.json`, JSON.stringify(brief, null, 2), 'application/json')
  const menu = useRef<HTMLDetailsElement>(null)
  const close = (refocus = false) => {
    const el = menu.current
    if (!el?.open) return
    el.open = false
    if (refocus) el.querySelector('summary')?.focus()
  }
  useEffect(() => {
    const onDown = (e: PointerEvent) => { if (menu.current && !menu.current.contains(e.target as Node)) close() }
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') close(true) }
    document.addEventListener('pointerdown', onDown)
    document.addEventListener('keydown', onKey)
    return () => { document.removeEventListener('pointerdown', onDown); document.removeEventListener('keydown', onKey) }
  }, [])
  return (
    <div className="topbar-actions">
      <div className="export-full">
        <button className="btn btn-secondary btn-sm" onClick={onCopy}>
          {copied ? <Check size={14} aria-hidden="true" /> : <Copy size={14} aria-hidden="true" />}
          <span aria-live="polite">{copied ? 'Copied' : 'Copy Markdown'}</span>
        </button>
        <div className="btn-group" role="group" aria-label="Download">
          <button className="btn btn-secondary btn-sm" onClick={md}><Download size={14} aria-hidden="true" /> Markdown</button>
          <button className="btn btn-secondary btn-sm" onClick={json}>JSON</button>
        </div>
      </div>
      <details className="export-menu" ref={menu}>
        <summary className="btn btn-secondary btn-sm">Export <ChevronDown size={14} aria-hidden="true" /></summary>
        <div className="menu">
          <button type="button" onClick={() => { onCopy(); close(true) }}><Copy size={14} aria-hidden="true" />{copied ? 'Copied' : 'Copy Markdown'}</button>
          <button type="button" onClick={() => { md(); close(true) }}><Download size={14} aria-hidden="true" />Download Markdown</button>
          <button type="button" onClick={() => { json(); close(true) }}><Download size={14} aria-hidden="true" />Download JSON</button>
        </div>
      </details>
    </div>
  )
}

function RunBody({ run, demo, onResume, onRetry }: {
  run: Run; demo: boolean; onResume: (run: Run, value: unknown, summary: string) => void; onRetry: () => void
}) {
  if (run.brief) return <BriefView brief={run.brief} demo={demo} />
  if (run.phase === 'awaiting' && run.interrupt) {
    return run.interrupt.type === 'clarification'
      ? <ClarifyForm key={`${run.id}-${run.interrupt.round}`} request={run.interrupt.request} round={run.interrupt.round}
          questions={run.interrupt.questions} onAnswer={(a, s) => onResume(run, a, s)} />
      : <PlanReviewForm key={run.id} plan={run.interrupt.plan} onDecide={(v, s) => onResume(run, v, s)} />
  }
  if (run.phase === 'error') {
    return (
      <div className="state">
        <span className="state-icon state-icon-bad"><CircleAlert size={20} aria-hidden="true" /></span>
        <h2>The run stopped</h2>
        <p>{run.error}</p>
        <button className="btn btn-secondary" onClick={onRetry}><RotateCcw size={14} aria-hidden="true" /> Run again</button>
      </div>
    )
  }
  return <BriefSkeleton request={run.request} />
}

function BriefSkeleton({ request }: { request: string }) {
  return (
    <div className="skeleton" aria-busy="true" aria-label="Brief in progress">
      <p className="skeleton-caption">Researching “{request}”. The brief appears here when the run finishes; follow each step on the right.</p>
      <div className="sk sk-h1" />
      <div className="sk sk-line" style={{ width: '40%' }} />
      <div className="sk sk-block" />
      <div className="sk-row"><div className="sk sk-fig" /><div className="sk sk-fig" /><div className="sk sk-fig" /><div className="sk sk-fig" /></div>
      <div className="sk sk-line" /><div className="sk sk-line" /><div className="sk sk-line" style={{ width: '70%' }} />
    </div>
  )
}
