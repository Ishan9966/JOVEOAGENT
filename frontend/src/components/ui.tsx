import { AlertTriangle, CircleCheck, OctagonAlert, SignalHigh, SignalLow, SignalMedium } from 'lucide-react'
import type { ReactNode } from 'react'
import type { Confidence, Outlook } from '../types'

export function Logo() {
  return (
    <svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true" className="logo">
      <rect width="22" height="22" rx="6" fill="var(--accent)" />
      <path d="M6 14.5 9.5 10l3 2.5L16 7.5" fill="none" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="16" cy="7.5" r="1.5" fill="#fff" />
    </svg>
  )
}

type Tone = 'neutral' | 'accent' | 'good' | 'warn' | 'bad'

export function Badge({ tone = 'neutral', icon, children }: { tone?: Tone; icon?: ReactNode; children: ReactNode }) {
  return <span className={`badge badge-${tone}`}>{icon}{children}</span>
}

const CONF: Record<Confidence, { tone: Tone; icon: ReactNode }> = {
  High: { tone: 'good', icon: <SignalHigh size={14} aria-hidden="true" /> },
  Medium: { tone: 'warn', icon: <SignalMedium size={14} aria-hidden="true" /> },
  Low: { tone: 'bad', icon: <SignalLow size={14} aria-hidden="true" /> },
}

export function ConfidenceBadge({ level }: { level: Confidence }) {
  return <Badge tone={CONF[level].tone} icon={CONF[level].icon}>{level} confidence</Badge>
}

const OUTLOOK_ICON = { Favourable: CircleCheck, Competitive: AlertTriangle, 'Hard to fill': OctagonAlert }

export function OutlookIcon({ rating, size = 18 }: { rating: Outlook; size?: number }) {
  const Icon = OUTLOOK_ICON[rating]
  return <Icon size={size} aria-hidden="true" />
}
