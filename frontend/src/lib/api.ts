import type { Audit, AuditDetail, Observation } from '../types'

async function unwrap<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: response.statusText }))
    throw new Error(body.detail ?? `Request failed: ${response.status}`)
  }
  return response.json()
}

export async function listAudits(): Promise<Audit[]> {
  return unwrap(await fetch('/api/audits'))
}

export async function createAudit(title: string): Promise<Audit> {
  return unwrap(
    await fetch('/api/audits', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    }),
  )
}

export async function getAudit(auditId: number): Promise<AuditDetail> {
  return unwrap(await fetch(`/api/audits/${auditId}`))
}

export async function uploadDocument(auditId: number, file: File): Promise<AuditDetail> {
  const formData = new FormData()
  formData.append('file', file)
  return unwrap(await fetch(`/api/audits/${auditId}/documents`, { method: 'POST', body: formData }))
}

export async function generateChecklist(auditId: number): Promise<AuditDetail> {
  return unwrap(await fetch(`/api/audits/${auditId}/checklist/generate`, { method: 'POST' }))
}

export async function submitObservation(itemId: number, rawText: string): Promise<Observation> {
  return unwrap(
    await fetch(`/api/checklist/${itemId}/observations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ raw_text: rawText }),
    }),
  )
}

export async function selectParaphrase(observationId: number, selectedText: string): Promise<Observation> {
  return unwrap(
    await fetch(`/api/observations/${observationId}/select`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ selected_text: selectedText }),
    }),
  )
}

export async function computeSeverity(observationId: number): Promise<Observation> {
  return unwrap(await fetch(`/api/observations/${observationId}/severity`, { method: 'POST' }))
}

export async function generateSummary(auditId: number): Promise<AuditDetail> {
  return unwrap(await fetch(`/api/audits/${auditId}/summary/generate`, { method: 'POST' }))
}
