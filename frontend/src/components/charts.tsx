// Small purpose-built charts. One data hue (indigo); text always in text tokens;
// each chart has a hover layer and an accessible table or label fallback.
import { useState } from 'react'
import { fmtMoney } from '../format'

/** Salary strip: full disclosed range (track), middle 50% (band), median (marker). */
export function SalaryRange({ low, median, high, min, max, currency, n }: {
  low: number; median: number; high: number; min: number; max: number; currency: string; n: number
}) {
  const lo = Math.min(min, low), hi = Math.max(max, high)
  const pad = (hi - lo) * 0.03 || hi * 0.05
  const d0 = lo - pad, d1 = hi + pad
  const x = (v: number) => `${((v - d0) / (d1 - d0)) * 100}%`
  const [tip, setTip] = useState<{ text: string; at: number } | null>(null)
  return (
    <figure className="salary">
      <div className="salary-plot" onMouseLeave={() => setTip(null)} role="img"
        aria-label={`Middle 50% of disclosed annual pay ${fmtMoney(low, currency)} to ${fmtMoney(high, currency)}, median ${fmtMoney(median, currency)}, from ${n} postings`}>
        <div className="salary-track" style={{ left: x(lo), width: `calc(${x(hi)} - ${x(lo)})` }}
          onMouseEnter={() => setTip({ text: `Full range ${fmtMoney(lo, currency)} – ${fmtMoney(hi, currency)}`, at: (lo + hi) / 2 })} />
        <div className="salary-band" style={{ left: x(low), width: `calc(${x(high)} - ${x(low)})` }}
          onMouseEnter={() => setTip({ text: `Middle 50%: ${fmtMoney(low, currency)} – ${fmtMoney(high, currency)}`, at: (low + high) / 2 })} />
        <div className="salary-median" style={{ left: x(median) }}
          onMouseEnter={() => setTip({ text: `Median ${fmtMoney(median, currency)} · ${n} postings`, at: median })} />
        {tip && <div className="chart-tip" style={{ left: x(tip.at) }}>{tip.text}</div>}
      </div>
      <div className="salary-scale tnum">
        <span>{fmtMoney(lo, currency, true)}</span>
        <span>{fmtMoney(hi, currency, true)}</span>
      </div>
      <dl className="salary-legend">
        <div><dt><i className="key key-band" />25th percentile</dt><dd className="tnum">{fmtMoney(low, currency)}</dd></div>
        <div><dt><i className="key key-median" />Median</dt><dd className="tnum">{fmtMoney(median, currency)}</dd></div>
        <div><dt><i className="key key-band" />75th percentile</dt><dd className="tnum">{fmtMoney(high, currency)}</dd></div>
      </dl>
    </figure>
  )
}

/** Horizontal bars, one series: label, bar, count and share. Hover tooltip; table toggle. */
export function BarList({ rows, total, label, unit = 'postings', max = 10 }: {
  rows: { label: string; value: number }[]; total: number; label: string; unit?: string; max?: number
}) {
  const [hover, setHover] = useState<number | null>(null)
  const [table, setTable] = useState(false)
  const shown = rows.slice(0, max)
  const top = Math.max(...shown.map(r => r.value), 1)
  const share = (v: number) => (total ? Math.round((100 * v) / total) : 0)
  if (!shown.length) return <p className="muted">No data in this sample.</p>
  return (
    <div className="barlist">
      {table ? (
        <table className="table">
          <thead><tr><th scope="col">{label}</th><th scope="col" className="num">Postings</th><th scope="col" className="num">Share</th></tr></thead>
          <tbody>{shown.map(r => (
            <tr key={r.label}><td>{r.label}</td><td className="num">{r.value}</td><td className="num">{share(r.value)}%</td></tr>
          ))}</tbody>
        </table>
      ) : (
        <ul>
          {shown.map((r, i) => (
            <li key={r.label} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)} className={hover === i ? 'is-hover' : undefined}>
              <span className="bar-label" title={r.label}>{r.label}</span>
              <span className="bar-track"><span className="bar-fill" style={{ width: `${(r.value / top) * 100}%` }} /></span>
              <span className="bar-value tnum">{r.value}<span className="bar-share">{share(r.value)}%</span></span>
              {hover === i && <span className="chart-tip bar-tip">{r.label}: {r.value} of {total} {unit} ({share(r.value)}%)</span>}
            </li>
          ))}
        </ul>
      )}
      <button type="button" className="link-btn" onClick={() => setTable(t => !t)}>{table ? 'Show as chart' : 'Show as table'}</button>
    </div>
  )
}

/** Segmented bar for posting age: 7 days, 8–14, 15–30, older. Sequential ramp, newest darkest. */
export function Freshness({ d7, d14, d30, total }: { d7: number; d14: number; d30: number; total: number }) {
  if (!total) return null
  const parts = [
    { label: 'Last 7 days', v: d7, cls: 'seg-1' },
    { label: '8–14 days', v: d14 - d7, cls: 'seg-2' },
    { label: '15–30 days', v: d30 - d14, cls: 'seg-3' },
    { label: 'Older', v: total - d30, cls: 'seg-4' },
  ].filter(p => p.v > 0)
  return (
    <div className="fresh">
      <div className="fresh-bar" role="img" aria-label={parts.map(p => `${p.label}: ${p.v} postings`).join(', ')}>
        {parts.map(p => <span key={p.label} className={p.cls} style={{ flexGrow: p.v }} title={`${p.label}: ${p.v} postings`} />)}
      </div>
      <ul className="fresh-legend">
        {parts.map(p => <li key={p.label}><i className={`key ${p.cls}`} />{p.label}<b className="tnum">{p.v}</b></li>)}
      </ul>
    </div>
  )
}
