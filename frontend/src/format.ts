// Shared number formatting.
export const fmtMoney = (v: number | null | undefined, cur: string, compact = false) => {
  if (v == null) return 'n/a'
  try {
    return new Intl.NumberFormat('en', {
      style: 'currency', currency: cur, maximumFractionDigits: compact ? 1 : 0,
      notation: compact ? 'compact' : 'standard',
    }).format(v)
  } catch {
    return `${cur} ${Math.round(v).toLocaleString()}`
  }
}
