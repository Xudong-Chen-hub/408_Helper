/**
 * Studio API.
 */
import { api } from './client'

export interface StudioTask {
  id: string
  conversation_id: string | null
  task_type: string
  status: string
  output_path: string | null
  created_at: string | null
}

export interface StudioTaskList {
  tasks: StudioTask[]
}

export const studioApi = {
  generate: (taskType: string, convId?: string) =>
    api.post<StudioTask>('/api/studio/generate', {
      conversation_id: convId || null,
      task_type: taskType,
    }),

  list: (convId?: string) =>
    api.get<StudioTaskList>(`/api/studio/tasks${convId ? `?conv_id=${convId}` : ''}`),

  files: () =>
    api.get<StudioTaskList>('/api/studio/files'),
}
