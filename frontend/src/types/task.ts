export interface TaskStats {
  units: number
  videos: number
  pending: number
  finished: number
  unavailable: number
  locked: number
  skipped: number
}

export interface TaskProgress {
  scan_round: number
  stats: TaskStats
  current_title: string
  current_status: string
  current_percent: number
  current_progress: string
  current_muted: boolean
  current_rate: number
  pending_titles: string[]
  logs: string[]
  played_count: number
  completed_count: number
}

export type TaskStatus = "pending" | "queued" | "running" | "completed" | "failed" | "cancelled"

export interface Task {
  id: string
  course_url: string
  status: TaskStatus
  created_at: string
  error_message: string | null
  queue_position: number
  progress: TaskProgress
}

export interface QueueTaskPreview {
  id: string
  course_url: string
  status: TaskStatus
  queue_position: number
  created_at: string
}

export interface QueueInfo {
  max_concurrent: number
  running: number
  queued: number
  my_running: number
  my_queued: number
  my_next_position: number
  my_queue: QueueTaskPreview[]
}

export interface WsEvent {
  type: string
  data?: any
}
