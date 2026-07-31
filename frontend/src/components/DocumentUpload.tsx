import { useRef, useState, type ChangeEvent } from 'react'
import { generateChecklist, uploadDocument } from '../lib/api'
import type { AuditDetail } from '../types'
import { Button } from './ui/Button'
import { GlassPanel } from './ui/GlassPanel'

export function DocumentUpload({ audit, onChange }: { audit: AuditDetail; onChange: () => void }) {
  const [uploading, setUploading] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  async function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    setError(null)
    try {
      await uploadDocument(audit.id, file)
      onChange()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setUploading(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  async function handleGenerate() {
    setGenerating(true)
    setError(null)
    try {
      await generateChecklist(audit.id)
      onChange()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setGenerating(false)
    }
  }

  return (
    <GlassPanel className="p-4">
      <h2 className="mb-2 text-sm font-semibold tracking-wide text-gray-300 uppercase">Documents</h2>

      <label className="mb-3 block cursor-pointer rounded-lg border border-dashed border-white/15 px-4 py-4 text-center text-xs text-gray-400 transition-colors hover:border-amber-400/50 hover:text-amber-300">
        <input ref={fileInputRef} type="file" accept=".pdf" className="hidden" onChange={handleFileChange} disabled={uploading} />
        {uploading ? 'Extracting text…' : 'Click to upload a policy/procedure PDF'}
      </label>

      {error && <p className="mb-2 text-xs text-red-400">{error}</p>}

      {audit.documents.length > 0 && (
        <ul className="mb-3 space-y-1 text-xs text-gray-400">
          {audit.documents.map((doc) => (
            <li key={doc.id}>📄 {doc.filename}</li>
          ))}
        </ul>
      )}

      <Button disabled={audit.documents.length === 0 || generating} onClick={handleGenerate}>
        {generating ? 'Generating…' : audit.checklist_items.length > 0 ? 'Regenerate Checklist' : 'Generate Checklist'}
      </Button>
    </GlassPanel>
  )
}
