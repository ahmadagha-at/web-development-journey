export type DocumentInfo = { id: string; filename: string; pages: number; created_at: string }
export type Source = { document_id: string; filename: string; page: number; excerpt: string }
export type Turn = { id: string; question: string; answer: string; sources: Source[]; created_at: string }

export function fileUrl(id: string, page = 1) {
  return '/api/documents/' + encodeURIComponent(id) + '/file#page=' + page
}

export async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch('/api/' + path, options)
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(typeof body.detail === 'string' ? body.detail :
      res.status === 413 ? 'Bitte lade kleinere Dateien hoch.' : 'Anfrage fehlgeschlagen (' + res.status + ').')
  }
  return res.status === 204 ? undefined as T : res.json()
}

export const api = {
  status: () => request<{ configured: boolean }>('health'),
  documents: () => request<DocumentInfo[]>('documents'),
  history: () => request<Turn[]>('chat'),
  clear: () => request<void>('chat', { method: 'DELETE' }),
  remove: (id: string) => request<void>('documents/' + encodeURIComponent(id), { method: 'DELETE' }),
  upload: (files: File[]) => {
    const body = new FormData()
    files.forEach(file => body.append('files', file))
    return request<DocumentInfo[]>('documents', { method: 'POST', body })
  },
  ask: (question: string) => request<Turn>('chat', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  }),
}
