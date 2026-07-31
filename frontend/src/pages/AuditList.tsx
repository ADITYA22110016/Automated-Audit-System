import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { createAudit, listAudits } from '../lib/api'
import type { Audit } from '../types'
import { Button } from '../components/ui/Button'
import { GlassPanel } from '../components/ui/GlassPanel'

export function AuditList() {
  const [audits, setAudits] = useState<Audit[]>([])
  const [title, setTitle] = useState('')
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function refresh() {
    try {
      setAudits(await listAudits())
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  useEffect(() => {
    refresh()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function handleCreate(e: FormEvent) {
    e.preventDefault()
    if (!title.trim()) return
    setCreating(true)
    setError(null)
    try {
      await createAudit(title.trim())
      setTitle('')
      await refresh()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setCreating(false)
    }
  }

  return (
    <div className="mx-auto max-w-2xl p-6">
      <header className="mb-4">
        <div className="mb-1 flex items-center gap-2">
          <span className="rounded-full border border-amber-400/40 bg-amber-400/10 px-2.5 py-0.5 text-xs font-semibold tracking-wide text-amber-300 uppercase">
            Token-Budgeted
          </span>
          <span className="rounded-full border border-amber-400/40 bg-amber-400/10 px-2.5 py-0.5 text-xs font-semibold tracking-wide text-amber-300 uppercase">
            NVIDIA Nemotron
          </span>
        </div>
        <h1 className="text-2xl font-bold text-gray-100">Compliance Audit Copilot</h1>
        <p className="text-sm text-gray-500">
          Checklist generation, observation optimizer, AI severity scoring, and executive summary — each
          call respects an 8,000-token budget.
        </p>
      </header>

      <GlassPanel className="mb-4 p-4">
        <form onSubmit={handleCreate} className="flex gap-2">
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="New audit title, e.g. Q1 IT Security Audit"
            className="flex-1 rounded-lg border border-white/10 bg-white/5 px-4 py-2.5 text-sm text-gray-100 placeholder-gray-500 outline-none focus:border-amber-400/50"
          />
          <Button type="submit" disabled={!title.trim() || creating}>
            {creating ? 'Creating…' : 'New Audit'}
          </Button>
        </form>
      </GlassPanel>

      {error && <p className="mb-3 text-xs text-red-400">{error}</p>}

      <div className="space-y-2">
        {audits.length === 0 && <p className="text-sm text-gray-500">No audits yet — create one above.</p>}
        {audits.map((audit) => (
          <Link key={audit.id} to={`/audits/${audit.id}`}>
            <GlassPanel className="flex items-center justify-between p-4 transition-colors hover:border-amber-400/30">
              <div>
                <div className="font-medium text-gray-100">{audit.title}</div>
                <div className="text-xs text-gray-500">{new Date(audit.created_at).toLocaleString()}</div>
              </div>
              <span className="text-xs text-gray-500">{audit.executive_summary ? '✅ Summarized' : audit.status}</span>
            </GlassPanel>
          </Link>
        ))}
      </div>
    </div>
  )
}
