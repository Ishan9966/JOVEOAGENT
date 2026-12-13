import { CircleAlert, CircleCheck, CirclePause, LoaderCircle, Plus, X } from 'lucide-react'
import type { Run } from '../run'
import type { Health } from '../types'
import { Logo } from './ui'

interface Props {
  runs: Run[]
  activeId: string | null
  onSelect: (id: string | null) => void
  health: Health | null
  healthError: boolean
  userId: string
  onUserId: (v: string) => void
  prefs: Record<string, string>
  locked: boolean
  open: boolean
  hidden: boolean
  onClose: () => void
}

function RunIcon({ run }: { run: Run }) {
  if (run.phase === 'running') return <LoaderCircle size={15} className="spin" aria-label="Running" />
  if (run.phase === 'awaiting') return <CirclePause size={15} className="ic-warn" aria-label="Needs input" />
  if (run.phase === 'error') return <CircleAlert size={15} className="ic-bad" aria-label="Failed" />
  return <CircleCheck size={15} className="ic-muted" aria-label="Complete" />
}

const PREF_LABEL: Record<string, string> = { currency: 'Currency', country_code: 'Country', work_mode: 'Work mode' }

export function Sidebar({ runs, activeId, onSelect, health, healthError, userId, onUserId, prefs, locked, open, hidden, onClose }: Props) {
  const prefList = Object.entries(prefs).filter(([k]) => k in PREF_LABEL)
  const configured = health && !health.config_problems.length
  return (
    <aside className={`sidebar ${open ? 'is-open' : ''}`} aria-label="Navigation" inert={hidden}>
      <div className="sidebar-head">
        <div className="brand"><Logo /><span>Scout</span></div>
        <button className="icon-btn sidebar-close" onClick={onClose} aria-label="Close menu"><X size={16} /></button>
      </div>

      <button className="btn btn-secondary btn-block" onClick={() => onSelect(null)} aria-current={activeId === null ? 'page' : undefined}>
        <Plus size={15} aria-hidden="true" /> New brief
      </button>

      <nav className="nav-section" aria-label="Briefs this session">
        <h2 className="nav-title">Briefs</h2>
        {runs.length === 0 ? (
          <p className="nav-empty">Briefs from this session appear here.</p>
        ) : (
          <ul className="nav-list">
            {runs.map(r => (
              <li key={r.id}>
                <button className={`nav-item ${r.id === activeId ? 'is-active' : ''}`} onClick={() => onSelect(r.id)}
                  aria-current={r.id === activeId ? 'page' : undefined}>
                  <RunIcon run={r} />
                  <span className="nav-item-text">{r.brief ? `${r.brief.role}, ${r.brief.location}` : r.request}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </nav>

      <div className="sidebar-foot">
        <label className="field-compact">
          <span>Profile</span>
          <input value={userId} disabled={locked} spellCheck={false}
            onChange={e => onUserId(e.target.value.trim() || 'default')} aria-describedby="profile-help" />
        </label>
        <p id="profile-help" className="foot-help">
          {prefList.length
            ? <>Remembers {prefList.map(([k, v], i) => <span key={k}>{i > 0 && ', '}{PREF_LABEL[k]} <b>{String(v).toUpperCase()}</b></span>)}</>
            : 'Remembers your explicit currency and country between runs.'}
        </p>
        <div className="conn" role="status">
          <span className={`dot ${healthError ? 'dot-bad' : configured ? (health?.demo ? 'dot-neutral' : 'dot-good') : health ? 'dot-bad' : ''}`} aria-hidden="true" />
          <span className="conn-text">
            {healthError ? 'API not reachable'
              : !health ? 'Connecting'
              : !configured ? 'API keys missing'
              : health.demo ? 'Demo data · offline fakes'
              : `Live · Adzuna + ${health.model.replace(/^.*\//, '')}`}
          </span>
        </div>
      </div>
    </aside>
  )
}
