import { Check, CircleAlert, LoaderCircle, Pause, Minus } from 'lucide-react'
import { useEffect, useState } from 'react'
import { elapsed, stageViews, type Run, type StageStatus } from '../run'
import { Badge } from './ui'

function StageMarker({ status }: { status: StageStatus }) {
  const icon = {
    pending: null,
    active: <LoaderCircle size={12} className="spin" strokeWidth={2.5} />,
    waiting: <Pause size={10} strokeWidth={3} />,
    done: <Check size={12} strokeWidth={3} />,
    skipped: <Minus size={12} strokeWidth={3} />,
    failed: <CircleAlert size={12} strokeWidth={2.5} />,
  }[status]
  return <span className={`marker marker-${status}`} aria-hidden="true">{icon}</span>
}

const STATUS_TEXT: Record<StageStatus, string> = {
  pending: 'Not started', active: 'In progress', waiting: 'Waiting for you', done: 'Done', skipped: 'Skipped', failed: 'Failed',
}

function useNow(active: boolean) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    if (!active) return
    const t = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(t)
  }, [active])
  return now
}

export function RunPanel({ run }: { run: Run }) {
  const live = run.phase === 'running' || run.phase === 'awaiting'
  const now = useNow(live)
  const stages = stageViews(run)
  const status = {
    running: <Badge tone="accent" icon={<LoaderCircle size={13} className="spin" aria-hidden="true" />}>Running</Badge>,
    awaiting: <Badge tone="warn" icon={<Pause size={12} aria-hidden="true" />}>Needs your input</Badge>,
    done: <Badge tone="good" icon={<Check size={13} aria-hidden="true" />}>Complete</Badge>,
    error: <Badge tone="bad" icon={<CircleAlert size={13} aria-hidden="true" />}>Failed</Badge>,
  }[run.phase]

  return (
    <aside className="runpanel" aria-label="Agent run">
      <div className="runpanel-head">
        <h2>Agent run</h2>
        {status}
      </div>
      <p className="runpanel-meta">
        <span className="tnum">{elapsed(run.startedAt, run.endedAt ?? now)}</span>
        {run.reviewPlan && <span> · plan review on</span>}
      </p>

      <ol className="stepper" aria-label="Stages">
        {stages.map(s => (
          <li key={s.key} className={`step step-${s.status}`} aria-current={s.status === 'active' || s.status === 'waiting' ? 'step' : undefined}>
            <StageMarker status={s.status} />
            <div className="step-body">
              <span className="step-label">
                {s.label}<span className="sr-only">: {STATUS_TEXT[s.status]}</span>
                {s.badge && (
                  <span className="step-badge" aria-label={s.badge}>
                    <span className="badge-long" aria-hidden="true">{s.badge}</span>
                    <span className="badge-short" aria-hidden="true">{s.badge.replace(/^Attempt /, '')}</span>
                  </span>
                )}
              </span>
              {s.detail && <span className="step-detail">{s.detail}</span>}
            </div>
          </li>
        ))}
      </ol>

      <details className="activity" open={run.phase !== 'done'}>
        <summary>Activity log <span className="count tnum">{run.log.length}</span></summary>
        <ol className="log" aria-live="polite">
          {run.log.map((e, i) => (
            <li key={i} className={e.tone ? `log-${e.tone}` : undefined}>
              <time className="tnum">{elapsed(run.startedAt, e.at)}</time>
              <span>{e.message}</span>
            </li>
          ))}
        </ol>
      </details>
    </aside>
  )
}
