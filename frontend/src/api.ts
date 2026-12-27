import type { AnalysisResponse, HistoryItem } from './types'

export async function uploadDataset(file: File, sheetName?: string): Promise<AnalysisResponse> {
  const form = new FormData()
  form.append('file', file)
  const q = sheetName ? `?sheet_name=${encodeURIComponent(sheetName)}` : ''
  const res = await fetch(`/api/upload${q}`, { method: 'POST', body: form })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Upload failed' }))
    throw new Error(err.detail || 'Upload failed')
  }
  return res.json()
}

export async function pasteDataset(text: string): Promise<AnalysisResponse> {
  const res = await fetch('/api/paste', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Could not parse pasted data' }))
    throw new Error(err.detail || 'Could not parse pasted data')
  }
  return res.json()
}

export async function fetchSample(kind: 'product' | 'movie'): Promise<AnalysisResponse> {
  const res = await fetch(`/api/sample/${kind}`)
  if (!res.ok) throw new Error('Failed to load sample dataset')
  return res.json()
}

export async function reloadAnalysis(
  id: string,
  opts: { sheet_name?: string; domain?: string },
): Promise<AnalysisResponse> {
  const params = new URLSearchParams()
  if (opts.sheet_name) params.set('sheet_name', opts.sheet_name)
  if (opts.domain) params.set('domain', opts.domain)
  const res = await fetch(`/api/analysis/${encodeURIComponent(id)}?${params.toString()}`)
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Could not refresh analysis' }))
    throw new Error(err.detail || 'Could not refresh analysis')
  }
  return res.json()
}

export async function fetchHistory(): Promise<HistoryItem[]> {
  const res = await fetch('/api/history')
  if (!res.ok) return []
  return res.json()
}

export async function askAnalyst(
  analysisId: string,
  question: string,
): Promise<{ answer: string; engine: string; suggestions: string[] }> {
  const res = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ analysis_id: analysisId, question }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Chat request failed' }))
    throw new Error(err.detail || 'Chat request failed')
  }
  return res.json()
}

export function getExportUrl(analysisId: string, fmt: 'pdf' | 'excel' | 'csv'): string {
  return `/api/export/${encodeURIComponent(analysisId)}/${fmt}`
}
