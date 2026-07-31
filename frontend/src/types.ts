export interface Observation {
  id: number
  raw_text: string
  paraphrase_options: string[] | null
  selected_text: string | null
  severity_score: number | null
  severity_rationale: string | null
}

export interface ChecklistItem {
  id: number
  question_text: string
  category: string | null
  order_index: number
  observation: Observation | null
}

export interface DocumentInfo {
  id: number
  filename: string
  created_at: string
}

export interface Audit {
  id: number
  title: string
  status: string
  created_at: string
  executive_summary: string | null
  summary_generated_at: string | null
}

export interface AuditDetail extends Audit {
  documents: DocumentInfo[]
  checklist_items: ChecklistItem[]
}
