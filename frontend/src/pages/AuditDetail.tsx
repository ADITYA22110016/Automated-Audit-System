import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ChecklistItemCard } from '../components/ChecklistItemCard'
import { DocumentUpload } from '../components/DocumentUpload'
import { ExecutiveSummary } from '../components/ExecutiveSummary'
import { getAudit } from '../lib/api'
import type { AuditDetail as AuditDetailType } from '../types'

export function AuditDetail() {
  const { auditId } = useParams<{ auditId: string }>()
  const [audit, setAudit] = useState<AuditDetailType | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function refresh() {
    if (!auditId) return
    try {
      setAudit(await getAudit(Number(auditId)))
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  useEffect(() => {
    refresh()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [auditId])

  if (error) {
    return (
      <div className="mx-auto max-w-2xl p-6 text-sm text-red-400">
        {error} — <Link to="/" className="underline">back to audits</Link>
      </div>
    )
  }

  if (!audit) {
    return <div className="mx-auto max-w-2xl p-6 text-sm text-gray-500">Loading…</div>
  }

  return (
    <div className="mx-auto max-w-2xl space-y-4 p-6">
      <div>
        <Link to="/" className="text-xs text-amber-400 hover:underline">
          ← All audits
        </Link>
        <h1 className="text-2xl font-bold text-gray-100">{audit.title}</h1>
      </div>

      <DocumentUpload audit={audit} onChange={refresh} />

      {audit.checklist_items.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-sm font-semibold tracking-wide text-gray-300 uppercase">
            Checklist ({audit.checklist_items.length} items)
          </h2>
          {audit.checklist_items.map((item) => (
            <ChecklistItemCard key={item.id} item={item} onChange={refresh} />
          ))}
        </div>
      )}

      <ExecutiveSummary audit={audit} onChange={refresh} />
    </div>
  )
}
