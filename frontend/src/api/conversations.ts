/**
 * Conversation & Chat API.
 */
import { api, postSSE } from './client'

export interface ConvRecord {
  id: string
  document_id: string
  title: string | null
  created_at: string | null
}

export interface ConvList {
  conversations: ConvRecord[]
}

export interface MsgRecord {
  id: string
  conversation_id: string
  role: string
  content: string
  citations: string | null
  created_at: string | null
}

export interface MsgList {
  messages: MsgRecord[]
}

export interface Citation {
  chunk_id: string
  text: string
  source: string
}

export interface ChatResponse {
  answer: string
  citations: Citation[]
}

export const conversationsApi = {
  create: (docId: string, title?: string) =>
    api.post<ConvRecord>('/api/conversations', { document_id: docId, title }),

  list: (docId?: string) =>
    api.get<ConvList>(`/api/conversations${docId ? `?doc_id=${docId}` : ''}`),

  get: (id: string) =>
    api.get<ConvRecord>(`/api/conversations/${id}`),

  delete: (id: string) =>
    api.delete<{ detail: string }>(`/api/conversations/${id}`),

  rename: (id: string, title: string) =>
    api.post<ConvRecord>(`/api/conversations/${id}/rename`, { title }),

  ask: (convId: string, question: string) =>
    api.post<ChatResponse>('/api/chat/ask-sync', { conversation_id: convId, question }),

  askStream: (
    convId: string,
    question: string,
    onChunk: (text: string) => void,
    onCitations: (citations: unknown[]) => void,
  ) => postSSE('/api/chat/ask', { conversation_id: convId, question }, onChunk, onCitations),

  getMessages: (convId: string) =>
    api.get<MsgList>(`/api/chat/${convId}/messages`),
}
