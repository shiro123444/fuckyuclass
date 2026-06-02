import type { QueueInfo, Task } from "../types/task"
import type { LoginSession, Course } from "../types/login"
import { getUserId } from "../utils/userId"

const BASE = "/api"

/** Fetch wrapper that automatically includes the X-User-Id header. */
function authedFetch(url: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers)
  headers.set("X-User-Id", getUserId())
  return fetch(url, { ...init, headers })
}

export async function fetchTasks(): Promise<Task[]> {
  const res = await authedFetch(`${BASE}/tasks`)
  return res.json()
}

export async function fetchQueueInfo(): Promise<QueueInfo> {
  const res = await authedFetch(`${BASE}/queue`)
  return res.json()
}

export async function fetchTask(id: string): Promise<Task> {
  const res = await authedFetch(`${BASE}/tasks/${id}`)
  return res.json()
}

export async function createTask(course_url: string, cookie: string): Promise<Task> {
  const res = await authedFetch(`${BASE}/tasks`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ course_url, cookie }),
  })
  return res.json()
}

export async function cancelTask(id: string): Promise<{ success: boolean }> {
  const res = await authedFetch(`${BASE}/tasks/${id}/cancel`, { method: "POST" })
  return res.json()
}

export async function deleteTask(id: string): Promise<{ success: boolean }> {
  const res = await authedFetch(`${BASE}/tasks/${id}`, { method: "DELETE" })
  return res.json()
}

export async function selectVideo(id: string, title: string): Promise<{ success: boolean }> {
  const res = await authedFetch(`${BASE}/tasks/${id}/select`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  })
  return res.json()
}

export async function startLogin(domain: string): Promise<LoginSession> {
  const res = await authedFetch(`${BASE}/login/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ domain }),
  })
  return res.json()
}

export async function getLoginStatus(sessionId: string): Promise<LoginSession> {
  const res = await authedFetch(`${BASE}/login/${sessionId}/status`)
  return res.json()
}

export async function fetchCourses(sessionId: string): Promise<Course[]> {
  const res = await authedFetch(`${BASE}/login/${sessionId}/courses`)
  return res.json()
}
