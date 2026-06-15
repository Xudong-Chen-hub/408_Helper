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

export interface TextSourceIn {
  title: string
  content: string
}

export interface WebSearchIn {
  query: string
  mode?: string
  speed?: string
}

export const documentsApi = {
  upload: (file: File) =>
    uploadFile<DocRecord>('/api/documents/upload', file),

  list: () =>
    api.get<DocList>('/api/documents'),

  get: (id: string) =>
    api.get<DocRecord>(`/api/documents/${id}`),

  delete: (id: string) =>
    api.delete<{ detail: string }>(`/api/documents/${id}`),

  addText: (body: TextSourceIn) =>
    api.post<SourceRecord>('/api/sources/text', body),

  webSearch: (body: WebSearchIn) =>
    api.post<SourceRecord>('/api/sources/search', body),
}
