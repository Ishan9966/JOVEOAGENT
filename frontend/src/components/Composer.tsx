import { ArrowUp, CircleAlert } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'

const EXAMPLES = [
  { text: 'Data Analyst, Bangalore', note: 'Specific role and city' },
  { text: 'Engineer, Texas', note: 'Ambiguous: Scout will ask' },
  { text: 'Senior Product Designer, London', note: 'Seniority included' },
  { text: 'Underwater Welder, Austin', note: 'Niche: Scout broadens' },
]

interface Props {
  disabled: boolean
  problem: string | null
  onSubmit: (request: string, reviewPlan: boolean) => void
}

export function Composer({ disabled, problem, onSubmit }: Props) {
  const [text, setText] = useState('')
  const [reviewPlan, setReviewPlan] = useState(false)
  const ref = useRef<HTMLTextAreaElement>(null)
  useEffect(() => { ref.current?.focus() }, [])
  const can = !!text.trim() && !disabled
  const submit = () => { if (can) onSubmit(text.trim(), reviewPlan) }

  return (
    <div className="composer-page">
      <div className="composer-wrap">
        <h1 className="composer-title">What role are you hiring for?</h1>
        <p className="composer-sub">Describe the role and location. Scout researches live job postings and returns a market brief with pay, demand, skills and a hiring outlook.</p>

        {problem && (
          <div className="alert alert-bad" role="alert">
            <CircleAlert size={16} aria-hidden="true" />
            <div><b>Scout can’t run yet.</b> {problem}</div>
          </div>
        )}

        <form className="composer" onSubmit={e => { e.preventDefault(); submit() }}>
          <label htmlFor="request" className="sr-only">Hiring request</label>
          <textarea
            id="request" ref={ref} rows={3} value={text} maxLength={500}
            placeholder="e.g. Senior Data Analyst in Bangalore, hybrid"
            onChange={e => setText(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit() } }}
          />
          <div className="composer-bar">
            <label className="switch">
              <input type="checkbox" role="switch" checked={reviewPlan} onChange={e => setReviewPlan(e.target.checked)} />
              <span className="switch-track" aria-hidden="true"><span className="switch-thumb" /></span>
              <span>Review the search plan before fetching</span>
            </label>
            <button type="submit" className="btn btn-primary" disabled={!can}>
              Generate brief <ArrowUp size={15} aria-hidden="true" />
            </button>
          </div>
        </form>

        <p className="composer-note">Pay, demand and skill figures are computed from live Adzuna postings, not written by the model.</p>

        <div className="examples">
          <h2 className="examples-title" id="examples-title">Try an example</h2>
          <ul aria-labelledby="examples-title">
            {EXAMPLES.map(ex => (
              <li key={ex.text}>
                <button type="button" className="example" onClick={() => { setText(ex.text); ref.current?.focus() }}>
                  <span className="example-text">{ex.text}</span><span className="example-note">{ex.note}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  )
}
