export interface LoginSession {
  session_id: string
  domain: string
  status: "pending" | "scanning" | "confirmed" | "expired" | "failed"
  qr_code_url?: string
  cookie?: string
  message?: string
}

export interface Course {
  id: string
  name: string
  class_name?: string
  teacher: string
  course_url: string
}
