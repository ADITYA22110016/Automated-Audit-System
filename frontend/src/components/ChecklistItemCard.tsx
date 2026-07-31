import { useState } from 'react'
import { computeSeverity, selectParaphrase, submitObservation } from '../lib/api'
import type { ChecklistItem } from '../types'
import { SeverityBadge } from './SeverityBadge'
import { Button } from './ui/Button'
import { GlassPanel } from './ui/GlassPanel'

export function ChecklistItemCard({
  item,
  onChange,
}: {
  item: ChecklistItem
  onChange: () => void
}) {
  const [rawText, setRawText] = useState(item.observation?.raw_text ?? '')
  const [busy, setBusy] = useState<'optimize' | 'severity' | null>(null)
  const [error, setError] = useState<string | null>(null)

  const observation = item.observation

  async function handleOptimize() {
    if (!rawText.trim()) return
    setBusy('optimize')
    setError(null)
    try {
      await submitObservation(item.id, rawText.trim())
      onChange()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(null)
    }
  }

  async function handleSelect(text: string) {
    if (!observation) return
    setError(null)
    try {
      await selectParaphrase(observation.id, text)
      onChange()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  async function handleSeverity() {
    if (!observation) return
    setBusy('severity')
    setError(null)
    try {
      await computeSeverity(observation.id)
      onChange()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(null)
    }
  }

  return (
    <GlassPanel className="p-4">
      <div className="mb-2 flex items-start justify-between gap-3">
        <div>
          {item.category && (
            <span className="mb-1 inline-block rounded-full border border-amber-400/30 bg-amber-400/10 px-2 py-0.5 text-[10px] font-semibold tracking-wide text-amber-300 uppercase">
              {item.category}
            </span>
          )}
          <p className="text-sm font-medium text-gray-100">{item.question_text}</p>
        </div>
        {observation?.severity_score !== null && observation?.severity_score !== undefined && (
          <SeverityBadge score={observation.severity_score} />
        )}
      </div>

      {error && <p className="mb-2 text-xs text-red-400">{error}</p>}

      <textarea
        value={rawText}
        onChange={(e) => setRawText(e.target.value)}
        placeholder="Enter your raw audit observation…"
        rows={2}
        className="mb-2 w-full rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-gray-100 placeholder-gray-500 outline-none focus:border-amber-400/50"
      />
      <Button
        variant="ghost"
        className="mb-3"
        disabled={!rawText.trim() || busy === 'optimize'}
        onClick={handleOptimize}
      >
        {busy === 'optimize' ? 'Optimizing…' : 'Optimize Observation'}
      </Button>

      {observation?.paraphrase_options && (
        <div className="mb-3 space-y-2">
          <p className="text-xs font-semibold tracking-wide text-gray-400 uppercase">Choose a phrasing</p>
          {observation.paraphrase_options.map((option, i) => {
            const selected = observation.selected_text === option
            return (
              <button
                key={i}
                onClick={() => handleSelect(option)}
                className={`block w-full rounded-lg border p-3 text-left text-xs transition-colors ${
                  selected
                    ? 'border-amber-400/60 bg-amber-400/10 text-gray-100'
                    : 'border-white/10 bg-white/5 text-gray-300 hover:border-amber-400/30'
                }`}
              >
                {option}
              </button>
            )
          })}
        </div>
      )}

      {observation?.selected_text && observation.severity_score === null && (
        <Button disabled={busy === 'severity'} onClick={handleSeverity}>
          {busy === 'severity' ? 'Scoring…' : 'Compute AI Severity'}
        </Button>
      )}

      {observation?.severity_rationale && (
        <p className="mt-2 text-xs text-gray-400 italic">{observation.severity_rationale}</p>
      )}
    </GlassPanel>
  )
}
