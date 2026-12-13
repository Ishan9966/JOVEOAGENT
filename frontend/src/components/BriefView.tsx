import { ChevronRight, ExternalLink, FlaskConical } from 'lucide-react'
import { useState } from 'react'
import { fmtMoney } from '../format'
import type { Brief, Insight } from '../types'
import { BarList, Freshness, SalaryRange } from './charts'
import { ConfidenceBadge, OutlookIcon } from './ui'

const pct = (a: number, b: number) => (b ? Math.round((100 * a) / b) : 0)
const OUTLOOK_TONE = { Favourable: 'good', Competitive: 'warn', 'Hard to fill': 'bad' } as const
const DIMENSION = { demand: 'Demand', compensation: 'Pay', skills: 'Skills', other: 'Market' } as const

export function BriefView({ brief, demo }: { brief: Brief; demo: boolean }) {
  const { stats, recommendations: rec, hiring_outlook: outlook, run_notes: notes } = brief
  const comp = stats.compensation
  const d = stats.demand
  const n = stats.n_relevant
  const date = new Date(brief.generated_at).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })

  return (
    <article className="brief">
      <header className="brief-head">
        <h1>{brief.role}</h1>
        <p className="brief-meta">
          <span>{brief.location}</span><span aria-hidden="true">·</span>
          <span className="tnum">{n.toLocaleString()} relevant postings</span><span aria-hidden="true">·</span>
          <span>{date}</span>
          {demo && <span className="badge"><FlaskConical size={12} aria-hidden="true" />Synthetic demo data</span>}
        </p>
      </header>

      <section className={`outlook outlook-${OUTLOOK_TONE[outlook.rating]}`} aria-label="Hiring outlook">
        <OutlookIcon rating={outlook.rating} size={20} />
        <div>
          <p className="outlook-rating">Hiring outlook: <strong>{outlook.rating}</strong></p>
          <p className="outlook-reason">{outlook.reason}</p>
        </div>
      </section>

      <section className="section">
        <h2>Recommendations</h2>
        <div className="panel recs">
          <div className="rec">
            <h3>Advertise as</h3>
            <p className="rec-title">{rec.suggested_title}</p>
            <p className="rec-why">{rec.title_rationale}</p>
          </div>
          <div className="rec">
            <h3>Lead the job description with</h3>
            <ul className="tags">{rec.lead_skills.map(s => <li key={s} className="tag">{s}</li>)}</ul>
          </div>
          <div className="rec rec-wide">
            <h3>Salary band <span className="h3-note">annual, {comp.currency}</span></h3>
            {rec.salary_band && comp.minimum != null && comp.maximum != null ? (
              <SalaryRange low={rec.salary_band.low} median={rec.salary_band.median} high={rec.salary_band.high}
                min={comp.minimum} max={comp.maximum} currency={rec.salary_band.currency} n={rec.salary_band.based_on_postings} />
            ) : <p className="muted">Not enough postings disclose pay to suggest a reliable band.</p>}
            {rec.salary_note && <p className="rec-why">{rec.salary_note}</p>}
          </div>
        </div>
      </section>

      <dl className="figures" aria-label="Key figures">
        <div>
          <dt>Relevant postings</dt>
          <dd className="tnum">{n.toLocaleString()}</dd>
          <span>{stats.adzuna_total_matching ? `of ${stats.adzuna_total_matching.toLocaleString()} listed` : `${d.distinct_employers} employers`}</span>
        </div>
        <div>
          <dt>Median annual pay</dt>
          <dd className="tnum">{fmtMoney(comp.median, comp.currency, true)}</dd>
          <span>{comp.n_disclosed ? `from ${comp.n_disclosed} postings` : 'too few disclosed'}</span>
        </div>
        <div>
          <dt>Disclose pay</dt>
          <dd className="tnum">{pct(comp.n_disclosed, n)}%</dd>
          <span className="tnum">{comp.n_disclosed} of {n}</span>
        </div>
        <div>
          <dt>Posted in 14 days</dt>
          <dd className="tnum">{pct(d.within_14_days, n)}%</dd>
          <span>{d.distinct_employers} distinct employers</span>
        </div>
      </dl>

      <section className="section">
        <h2>Summary</h2>
        <p className="prose">{brief.summary}</p>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Insights</h2>
          <p className="section-note">Confidence: high 30+ supporting postings, medium 10–29, low under 10.</p>
        </div>
        <ul className="insights">
          {brief.insights.map((ins, i) => <InsightRow key={i} ins={ins} />)}
        </ul>
      </section>

      <div className="split">
        <section className="section">
          <h2>Most requested skills</h2>
          <p className="section-note">Share of postings that mention each skill, counted once per posting with spelling variants merged.</p>
          <BarList label="Skill" rows={stats.skills.map(s => ({ label: s.name, value: s.count }))} total={n} />
        </section>
        <section className="section">
          <h2>Who is hiring</h2>
          <p className="section-note">Top employers by relevant postings. The top five hold <span className="tnum">{d.top5_employer_share_pct}%</span>.</p>
          <BarList label="Employer" rows={d.top_employers.map(e => ({ label: e.name, value: e.count }))} total={n} max={5} />
          <h3 className="sub-h">Posting age</h3>
          <Freshness d7={d.within_7_days} d14={d.within_14_days} d30={d.within_30_days} total={n} />
        </section>
      </div>

      <Methodology notes={notes} />
    </article>
  )
}

function InsightRow({ ins }: { ins: Insight }) {
  const [open, setOpen] = useState(false)
  const hasEv = ins.evidence.length > 0
  return (
    <li className="insight">
      <p className="insight-text">{ins.statement}</p>
      <div className="insight-meta">
        <ConfidenceBadge level={ins.confidence} />
        <span className="meta-item tnum">{ins.postings_count} postings</span>
        <span className="meta-item">{DIMENSION[ins.dimension]}</span>
        {hasEv && (
          <button className="link-btn evidence-toggle" aria-expanded={open} onClick={() => setOpen(o => !o)}>
            <ChevronRight size={14} className={open ? 'rot' : undefined} aria-hidden="true" />
            {open ? 'Hide' : 'Show'} {ins.evidence.length} sample posting{ins.evidence.length === 1 ? '' : 's'}
          </button>
        )}
      </div>
      {open && (
        <ul className="evidence">
          {ins.evidence.map(e => (
            <li key={e.posting_id}>
              {e.url
                ? <a href={e.url} target="_blank" rel="noreferrer noopener">{e.title}<ExternalLink size={12} aria-label="(opens in new tab)" /></a>
                : <span>{e.title}</span>}
              <span className="muted">{e.company}</span>
            </li>
          ))}
        </ul>
      )}
    </li>
  )
}

function Methodology({ notes }: { notes: Brief['run_notes'] }) {
  const funnel = [
    ['Fetched', notes.postings_fetched], ['Unique', notes.postings_after_dedupe],
    ['Analysed', notes.postings_analysed], ['Relevant', notes.postings_relevant],
  ] as const
  const lists = [['Assumptions', notes.assumptions], ['Data caveats', notes.data_caveats], ['Errors handled', notes.errors]] as const
  return (
    <section className="section">
      <h2>How this brief was made</h2>
      <ol className="funnel" aria-label="Posting funnel">
        {funnel.map(([label, v]) => <li key={label}><span className="tnum">{v.toLocaleString()}</span>{label}</li>)}
      </ol>

      <div className="panel disclosures">
        <details open={notes.questions_asked.length > 0}>
          <summary>Clarifying questions <span className="count tnum">{notes.questions_asked.length}</span></summary>
          {notes.questions_asked.length ? (
            <dl className="qa">{notes.questions_asked.map((q, i) => (
              <div key={i}><dt>{q.question}</dt><dd>{q.answer}</dd></div>
            ))}</dl>
          ) : <p className="muted">None. The request named a specific role and location.</p>}
        </details>
        <details>
          <summary>Searches run <span className="count tnum">{notes.search_attempts.length}</span></summary>
          <div className="table-scroll">
            <table className="table">
              <thead><tr>
                <th scope="col">Attempt</th><th scope="col">Titles</th><th scope="col">Where</th>
                <th scope="col" className="num">Days</th><th scope="col" className="num">API calls</th><th scope="col" className="num">New</th>
              </tr></thead>
              <tbody>{notes.search_attempts.map(a => (
                <tr key={a.attempt}>
                  <td className="tnum">{a.attempt}</td><td>{a.title_variants.join(', ')}</td>
                  <td>{a.where || 'Whole country'} ({a.country_code.toUpperCase()})</td>
                  <td className="num">{a.max_days_old}</td><td className="num">{a.api_calls}</td><td className="num">{a.new_unique_postings}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </details>
        {lists.map(([title, list]) => list.length ? (
          <details key={title}>
            <summary>{title} <span className="count tnum">{list.length}</span></summary>
            <ul className="bullets">{list.map((x, i) => <li key={i}>{x}</li>)}</ul>
          </details>
        ) : null)}
        {notes.models_used.length > 0 && (
          <p className="models">Models: {notes.models_used.join(', ')}</p>
        )}
      </div>
    </section>
  )
}
