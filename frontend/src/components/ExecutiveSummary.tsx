import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { generateSummary } from '../lib/api'
import type { AuditDetail } from '../types'
import { Button } from './ui/Button'
import { GlassPanel } from './ui/GlassPanel'

export function ExecutiveSummary({ audit, onChange }: { audit: AuditDetail; onChange: () => void }) {
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const hasObservations = audit.checklist_items.some((item) => item.observation !== null)

  async function handleGenerate() {
    setGenerating(true)
    setError(null)
    try {
      await generateSummary(audit.id)
      onChange()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setGenerating(false)
    }
  }

  return (
    <GlassPanel className="p-4">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="text-sm font-semibold tracking-wide text-gray-300 uppercase">Executive Summary</h2>
        <Button disabled={!hasObservations || generating} onClick={handleGenerate}>
          {generating ? 'Generating…' : audit.executive_summary ? 'Regenerate' : 'Generate Summary'}
        </Button>
      </div>

      {error && <p className="mb-2 text-xs text-red-400">{error}</p>}

      {!audit.executive_summary && (
        <p className="text-sm text-gray-500">
          {hasObservations
            ? 'Ready to generate — click above.'
            : 'Add at least one observation before generating the executive summary.'}
        </p>
      )}

      {audit.executive_summary && (
        <div className="text-sm leading-relaxed text-gray-200">
          <ReactMarkdown>{audit.executive_summary}</ReactMarkdown>
        </div>
      )}
    </GlassPanel>
  )
}
