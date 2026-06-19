/**
 * Document API — typed wrappers around backend endpoints.
 */
import { api, uploadFile } from './client'

export interface DocRecord {
  id: string
  filename: string
  file_type: string | null
  file_path: string | null
  chunk_count: number
  status: string
  created_at: string | null
  conversation_count: number
  message_count: number
  sources?: SourceRecord[]
}

export interface DocList {
  documents: DocRecord[]
  total: number
}

export interface SourceRecord {
  id: string
  document_id: string | null
  source_type: string
  title: string
  content: string
  chunk_count: number
  created_at: string | null
}

export interface SourceList {
  sources: SourceRecord[]
}

export interface TextSourceIn {
  title: string
  content: string
  document_id?: string
}

export interface WebSearchIn {
  query: string
  mode?: string
  speed?: string
  document_id?: string
}

export const documentsApi = {
  upload: (file: File) =>
    uploadFile<DocRecord>('/api/documents/upload', file),

  create: (title?: string) =>
    api.post<DocRecord>('/api/documents/create', { title }),

  list: () =>
    api.get<DocList>('/api/documents'),

  get: (id: string) =>
    api.get<DocRecord>(`/api/documents/${id}`),

  rename: (id: string, filename: string) =>
    api.patch<DocRecord>(`/api/documents/${id}`, { filename }),

  delete: (id: string) =>
    api.delete<{ detail: string }>(`/api/documents/${id}`),

  addText: (body: TextSourceIn) =>
    api.post<SourceRecord>('/api/sources/text', body),

  listSources: (docId?: string) =>
    api.get<SourceList>(`/api/sources${docId ? `?document_id=${docId}` : ''}`),

  webSearch: (body: WebSearchIn) =>
    api.post<SourceRecord>('/api/sources/search', body),
}
