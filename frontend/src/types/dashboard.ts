export interface DashboardSummary {
  totalTasks: number;
  runningTasks: number;
  completedTasks: number;
  failedTasks: number;
  cancelledTasks: number;
  totalVideos: number;
  pendingVideos: number;
  finishedVideos: number;
  totalCompleted: number;
  overallPercent: number;
}
