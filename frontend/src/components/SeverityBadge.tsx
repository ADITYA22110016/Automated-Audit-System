export function SeverityBadge({ score }: { score: number }) {
  const color =
    score < 0.34
      ? 'text-emerald-400 border-emerald-400/40 bg-emerald-400/10'
      : score < 0.67
        ? 'text-amber-400 border-amber-400/40 bg-amber-400/10'
        : 'text-red-400 border-red-400/40 bg-red-400/10'

  return (
    <span className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${color}`}>
      Severity {score.toFixed(2)}
    </span>
  )
}
