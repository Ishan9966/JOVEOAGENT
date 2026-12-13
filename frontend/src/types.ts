export type Confidence = 'High' | 'Medium' | 'Low'
export type Outlook = 'Favourable' | 'Competitive' | 'Hard to fill'

export interface EvidenceRef { posting_id: string; title: string; company: string; url?: string | null }
export interface Insight {
  dimension: 'demand' | 'compensation' | 'skills' | 'other'
  statement: string
  confidence: Confidence
  postings_count: number
  evidence: EvidenceRef[]
}
export interface SalaryBand { currency: string; period: 'annual'; low: number; median: number; high: number; based_on_postings: number }
export interface SearchAttempt {
  attempt: number; title_variants: string[]; where: string; country_code: string; max_days_old: number
  api_calls: number; new_unique_postings: number; relevant_after_attempt: number; note: string
}
export interface RunNotes {
  questions_asked: { round: number; question: string; answer: string }[]
  postings_fetched: number; postings_after_dedupe: number; postings_relevant: number; postings_analysed: number
  search_attempts: SearchAttempt[]
  assumptions: string[]; data_caveats: string[]; errors: string[]; models_used: string[]
}
export interface Stats {
  currency: string
  n_relevant: number
  adzuna_total_matching: number
  demand: {
    within_7_days: number; within_14_days: number; within_30_days: number; median_age_days: number | null
    top_employers: { name: string; count: number }[]; top5_employer_share_pct: number; distinct_employers: number
  }
  compensation: {
    currency: string; n_disclosed: number; n_postings: number; median: number | null; p25: number | null; p75: number | null
    minimum: number | null; maximum: number | null; disclosure_share: number
  }
  skills: { name: string; count: number; share: number }[]
  top_titles: { title: string; count: number }[]
  skill_extraction: string
}
export interface Brief {
  role: string; location: string; generated_at: string; summary: string
  insights: Insight[]
  recommendations: { suggested_title: string; title_rationale: string; salary_band: SalaryBand | null; salary_note: string; lead_skills: string[] }
  hiring_outlook: { rating: Outlook; reason: string }
  run_notes: RunNotes
  stats: Stats
}

export interface SearchPlan {
  title_variants: string[]; where: string; country_code: string; max_days_old: number; target_postings: number; rationale: string
}

export type Interrupt =
  | { type: 'clarification'; round: number; request: string; questions: string[] }
  | { type: 'plan_review'; plan: SearchPlan; message: string }

export type RunEvent =
  | { event: 'started'; thread_id: string }
  | { event: 'progress'; node: string; message: string }
  | { event: 'awaiting_input'; thread_id: string; interrupt: Interrupt }
  | { event: 'complete'; thread_id: string; brief: Brief; markdown: string }
  | { event: 'error'; message: string }
  | { event: 'unknown'; message: string }

export interface Health { ok: boolean; config_problems: string[]; model: string; demo?: boolean }
