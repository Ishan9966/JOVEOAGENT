import { MessageCircleQuestion, ListChecks } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { SearchPlan } from '../types'

/** Pull the options a question already names ("software, civil, mechanical or electrical?"). */
function optionsIn(question: string): string[] {
  const m = question.match(/(?::|such as|like|e\.g\.)\s*([^?]+)\?*\s*$/i)
  if (!m) return []
  const parts = m[1].split(/,\s*|\s+or\s+/).map(p => p.trim().replace(/^(?:a|an|the)\s+/i, '')).filter(Boolean)
  return parts.length >= 2 && parts.length <= 6 && parts.every(p => p.length <= 30) ? parts.map(p => p[0].toUpperCase() + p.slice(1)) : []
}

export function ClarifyForm({ request, round, questions, onAnswer }: {
  request: string; round: number; questions: string[]
  onAnswer: (answers: string[], summary: string) => void
}) {
  const [answers, setAnswers] = useState(() => questions.map(() => ''))
  const first = useRef<HTMLInputElement>(null)
  useEffect(() => { first.current?.focus() }, [])
  const set = (i: number, v: string) => setAnswers(a => a.map((x, j) => (j === i ? v : x)))
  const any = answers.some(a => a.trim())

  return (
    <section className="pause" aria-labelledby="pause-title">
      <div className="pause-head">
        <span className="pause-icon"><MessageCircleQuestion size={18} aria-hidden="true" /></span>
        <div>
          <h2 id="pause-title">{round > 1 ? 'One more thing before searching' : 'A few details before searching'}</h2>
          <p>“{request}” could mean several different markets. Your answers decide which postings Scout pulls.</p>
        </div>
      </div>
      <form className="pause-form" onSubmit={e => {
        e.preventDefault()
        onAnswer(answers.map(a => a.trim()), answers.filter(a => a.trim()).join(' · ') || 'Skipped')
      }}>
        {questions.map((q, i) => (
          <label key={i} className="field">
            <span className="field-label">{q}</span>
            <input ref={i === 0 ? first : undefined} value={answers[i]} onChange={e => set(i, e.target.value)}
              placeholder={optionsIn(q).length ? 'Pick one below or type your own' : 'Type your answer'} />
            {optionsIn(q).length > 0 && (
              <span className="picks" role="group" aria-label="Suggested answers">
                {optionsIn(q).map(o => (
                  <button key={o} type="button" className={`pick ${answers[i] === o ? 'is-on' : ''}`} aria-pressed={answers[i] === o}
                    onClick={() => set(i, o)}>{o}</button>
                ))}
              </span>
            )}
          </label>
        ))}
        <div className="pause-actions">
          <button type="submit" className="btn btn-primary" disabled={!any}>Continue</button>
          <button type="button" className="btn btn-ghost" onClick={() => onAnswer(questions.map(() => ''), 'Skipped')}>
            Skip, use sensible defaults
          </button>
        </div>
      </form>
    </section>
  )
}

const DAYS = [7, 14, 30, 60, 90]

export function PlanReviewForm({ plan, onDecide }: {
  plan: SearchPlan
  onDecide: (value: { action: 'approve' } | { action: 'edit'; plan: Partial<SearchPlan> }, summary: string) => void
}) {
  const [titles, setTitles] = useState(plan.title_variants.join(', '))
  const [where, setWhere] = useState(plan.where)
  const [days, setDays] = useState(plan.max_days_old)
  const [target, setTarget] = useState(plan.target_postings)

  const edits: Partial<SearchPlan> = {}
  const tv = titles.split(',').map(t => t.trim()).filter(Boolean)
  if (tv.join('|') !== plan.title_variants.join('|')) edits.title_variants = tv
  if (where.trim() !== plan.where) edits.where = where.trim()
  if (days !== plan.max_days_old) edits.max_days_old = days
  if (target !== plan.target_postings) edits.target_postings = target
  const changed = Object.keys(edits).length > 0

  return (
    <section className="pause" aria-labelledby="pause-title">
      <div className="pause-head">
        <span className="pause-icon"><ListChecks size={18} aria-hidden="true" /></span>
        <div>
          <h2 id="pause-title">Review the search plan</h2>
          <p>{plan.rationale || 'Approve it as is, or adjust any field before Scout fetches postings.'}</p>
        </div>
      </div>
      <form className="pause-form" onSubmit={e => {
        e.preventDefault()
        if (changed) onDecide({ action: 'edit', plan: edits }, `Edited: ${Object.keys(edits).join(', ').replace(/_/g, ' ')}`)
        else onDecide({ action: 'approve' }, 'Approved as planned')
      }}>
        <label className="field">
          <span className="field-label">Job titles to search</span>
          <input value={titles} onChange={e => setTitles(e.target.value)} />
          <span className="field-help">Comma separated, up to six.</span>
        </label>
        <div className="field-row">
          <label className="field">
            <span className="field-label">Location</span>
            <input value={where} onChange={e => setWhere(e.target.value)} placeholder="Whole country" />
            <span className="field-help">Country: {plan.country_code.toUpperCase()}</span>
          </label>
          <label className="field">
            <span className="field-label">Posted within</span>
            <select value={days} onChange={e => setDays(Number(e.target.value))}>
              {[...new Set([...DAYS, plan.max_days_old])].sort((a, b) => a - b).map(d => <option key={d} value={d}>Last {d} days</option>)}
            </select>
          </label>
          <label className="field">
            <span className="field-label">Target postings</span>
            <input type="number" min={20} max={300} step={10} value={target} onChange={e => setTarget(Number(e.target.value) || plan.target_postings)} />
          </label>
        </div>
        <div className="pause-actions">
          <button type="submit" className="btn btn-primary">{changed ? 'Save changes and search' : 'Approve and search'}</button>
          {changed && (
            <button type="button" className="btn btn-ghost" onClick={() => {
              setTitles(plan.title_variants.join(', ')); setWhere(plan.where); setDays(plan.max_days_old); setTarget(plan.target_postings)
            }}>Reset</button>
          )}
        </div>
      </form>
    </section>
  )
}
