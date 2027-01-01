import { http } from '@/lib/http'

export interface ThreadSummary {
  id: string
  title: string
  created_at: string
  updated_at: string
}

export interface ThreadMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  created_at: string
  usage_metadata: Record<string, unknown> | null
  citations: MessageCitation[]
}

export interface MessageCitation {
  id: string
  citation_index: number
  chunk_id: string
  excerpt: string
  metadata: Record<string, unknown>
}

export interface ThreadDetail extends ThreadSummary {
  messages: ThreadMessage[]
}

export const api = {
  get: http.get,
  post: http.post,
  put: http.put,
  patch: http.patch,
  delete: http.delete,
  listThreads: () => http.get<ThreadSummary[]>('/threads'),
  createThread: (title?: string) => http.post<ThreadSummary>('/threads', { title }),
  getThread: (threadId: string) => http.get<ThreadDetail>(`/threads/${encodeURIComponent(threadId)}`),
  deleteThread: (threadId: string) => http.delete<void>(`/threads/${encodeURIComponent(threadId)}`),
}
