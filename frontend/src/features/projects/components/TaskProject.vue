<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import gsap from "gsap";

import Layout from "../../../components/Layout.vue";
import HologramBox from "../../../components/HologramBox.vue";
import Link from "../../../components/Link.vue";
import StatusBadge from "../../../components/StatusBadge.vue";
import ProgressCount from "../../home/components/ProgressCount.vue";
import { cancelTask, deleteTask, fetchTask, fetchTasks, selectVideo } from "../../../api/tasks";
import { useWebSocket } from "../../../composables/useWebSocket";
import { useRouter } from "../../../composables/useRouter";

import type { Task } from "../../../types/task";

const props = defineProps<{
  taskId: string;
}>();

const router = useRouter();
const task = ref<Task | null>(null);
const companions = ref<Task[]>([]);
const loading = ref(true);
const logListRef = ref<HTMLElement | null>(null);
const heroRef = ref<HTMLElement | null>(null);
const panelsRef = ref<HTMLElement | null>(null);

const { connected, onEvent } = useWebSocket(`/ws/tasks/${props.taskId}`);

const overallPercent = () => {
  if (!task.value) return 0;
  const total = Math.max(task.value.progress.stats.videos, 1);
  const finished = task.value.progress.stats.finished + task.value.progress.completed_count;
  return (finished / total) * 100;
};

const currentPercent = computed(() => Math.max(0, Math.min(100, Math.round(task.value?.progress.current_percent || 0))));
const activeCompanions = computed(() =>
  companions.value.filter((item) => item.id !== props.taskId && item.status === "running").slice(0, 4),
);

const scrollLogsToBottom = async () => {
  await nextTick();
  if (logListRef.value) {
    logListRef.value.scrollTop = logListRef.value.scrollHeight;
  }
};

const loadTask = async () => {
  loading.value = true;
  try {
    task.value = await fetchTask(props.taskId);
    companions.value = await fetchTasks();
  } catch (error) {
    console.error("Failed to load task:", error);
    task.value = null;
  } finally {
    loading.value = false;
  }
};

const handleCancel = async () => {
  if (!task.value) return;
  await cancelTask(task.value.id);
  task.value.status = "cancelled";
};

const handleDelete = async () => {
  if (!task.value) return;
  await deleteTask(task.value.id);
  router.push("/");
};

onEvent((event) => {
  if (!task.value) return;

  if (event.type === "init") {
    task.value = event.data as Task;
  } else if (event.type === "scan") {
    task.value.progress.scan_round++;
    task.value.progress.stats = event.data.stats;
    task.value.progress.pending_titles = event.data.pending_titles;
  } else if (event.type === "start") {
    task.value.progress.current_title = event.data.title;
    task.value.progress.current_status = "打开视频";
    task.value.progress.current_percent = 0;
    task.value.progress.played_count = event.data.index;
    if (switchingToTitle.value === event.data.title) {
      switchingToTitle.value = null;
    }
    const index = task.value.progress.pending_titles.indexOf(event.data.title);
    if (index === 0) {
      task.value.progress.pending_titles = task.value.progress.pending_titles.slice(1);
    }
  } else if (event.type === "settings") {
    task.value.progress.current_muted = event.data.muted;
    task.value.progress.current_rate = event.data.rate;
  } else if (event.type === "playing") {
    task.value.progress.current_percent = event.data.percent;
    task.value.progress.current_progress = `${event.data.current?.toFixed(1)}/${event.data.duration?.toFixed(1)}s`;
    task.value.progress.current_status = event.data.paused ? "暂停" : "播放中";
    task.value.progress.current_muted = event.data.muted;
    task.value.progress.current_rate = event.data.rate;
    if (switchingToTitle.value === event.data.title) {
      switchingToTitle.value = null;
    }
  } else if (event.type === "finished") {
    task.value.progress.completed_count = event.data.completed_count;
    task.value.progress.current_status = "完成";
  } else if (event.type === "log") {
    task.value.progress.logs.push(event.data.message);
    task.value.progress.logs = task.value.progress.logs.slice(-50);
    scrollLogsToBottom();
  } else if (event.type === "error") {
    task.value.error_message = event.data.message;
    task.value.progress.logs.push(`[错误] ${event.data.message}`);
    scrollLogsToBottom();
  } else if (event.type === "cancelled") {
    task.value.status = "cancelled";
  } else if (event.type === "completed") {
    task.value.status = "completed";
  }
});

const switchingToTitle = ref<string | null>(null);

const handleSelectVideo = async (title: string) => {
  if (!task.value || switchingToTitle.value) return;
  switchingToTitle.value = title;
  try {
    await selectVideo(task.value.id, title);
    task.value.progress.logs.push(`[控制台] 已请求切换至视频: ${title}`);
    scrollLogsToBottom();
  } catch (error) {
    console.error("Failed to select video:", error);
  } finally {
    setTimeout(() => {
      if (switchingToTitle.value === title) {
        switchingToTitle.value = null;
      }
    }, 4000);
  }
};

watch(() => props.taskId, loadTask, { immediate: true });
onMounted(scrollLogsToBottom);

/* ── Entrance animations ──────────────────── */
onMounted(() => {
  if (heroRef.value && panelsRef.value) {
    gsap.fromTo(heroRef.value,
      { opacity: 0, y: 32 },
      { opacity: 1, y: 0, duration: 0.65, ease: "power2.out", delay: 0.1 }
    );
    gsap.fromTo(panelsRef.value,
      { opacity: 0, y: 40 },
      { opacity: 1, y: 0, duration: 0.7, ease: "power2.out", delay: 0.3 }
    );
  }
});
</script>

<template>
  <Layout class="task-project">
    <div v-if="loading" class="task-project-empty">
      <span class="task-project-empty-pulse">⟳</span>
      加载任务中...
    </div>
    <div v-else-if="!task" class="task-project-empty">未找到该任务。</div>

    <template v-else>
      <section ref="heroRef" class="task-project-hero grid">
        <div class="task-project-title-block">
          <p class="task-project-kicker">课程任务面板</p>
          <h1 class="task-project-title">任务 {{ task.id.slice(0, 8).toUpperCase() }}</h1>
          <p class="task-project-copy">
            {{ task.progress.current_title || "等待任务扫描或视频事件..." }}
          </p>
        </div>
        <div class="task-project-actions">
          <StatusBadge :status="task.status" />
          <span class="task-project-link" :class="{ 'task-project-link--live': connected }">
            {{ connected ? "● LIVE" : "○ 等待重连" }}
          </span>
          <button v-if="task.status === 'running'" class="task-project-button task-project-button-warning" @click="handleCancel">
            取消任务
          </button>
          <button v-else class="task-project-button task-project-button-danger" @click="handleDelete">删除任务</button>
        </div>
      </section>

      <div ref="panelsRef" class="task-project-dashboard">

        <div class="task-project-row-top">
          <div class="task-project-panel task-project-panel--water">
            <HologramBox>
              <template #title>水位监测</template>
              <div class="task-project-tank-wrap">
                <div class="task-project-tank" :style="{ '--task-water': `${currentPercent}%` }">
                  <span class="tank-bubble" v-for="i in 6" :key="i"
                    :style="{
                      left: `${10 + (i * 13) % 70}%`,
                      animationDelay: `${i * 0.7}s`,
                      animationDuration: `${2.5 + i * 0.6}s`,
                      width: `${4 + (i % 3) * 3}px`,
                      height: `${4 + (i % 3) * 3}px`,
                    }"
                  ></span>
                  <div class="task-project-water"></div>
                  <div class="task-project-wave"></div>
                  <strong>{{ currentPercent }}%</strong>
                </div>
                <div class="task-project-tank-copy">
                  <div v-if="task.status === 'running'" class="task-project-current-inline">
                    <span class="task-project-label-sm">当前视频</span>
                    <strong>{{ task.progress.current_title || "等待开始" }}</strong>
                    <div class="task-project-current-meta">
                      <span>{{ task.progress.current_status || "等待" }}</span>
                      <span v-if="task.progress.current_progress" class="task-project-sep">·</span>
                      <span v-if="task.progress.current_progress">{{ task.progress.current_progress }}</span>
                      <span v-if="task.progress.current_muted" class="task-project-sep">·</span>
                      <span v-if="task.progress.current_muted">静音</span>
                      <span v-if="task.progress.current_rate !== 1" class="task-project-sep">·</span>
                      <span v-if="task.progress.current_rate !== 1">{{ task.progress.current_rate }}x</span>
                    </div>
                    <ProgressCount
                      :percent="overallPercent()"
                      label="总体完成度"
                    />
                  </div>
                  <div v-else class="task-project-current-inline">
                    <span class="task-project-label-sm">状态</span>
                    <strong>{{ task.progress.current_status || "等待播放" }}</strong>
                    <p class="task-project-status-hint">水位跟随当前视频播放进度实时上升</p>
                  </div>
                </div>
              </div>
            </HologramBox>
          </div>

          <div class="task-project-panel task-project-panel--side">
            <HologramBox>
              <template #title>同伴在线</template>
              <div class="task-project-companions">
                <div v-if="activeCompanions.length === 0" class="task-project-companion-empty">
                  暂无其他同伴正在刷课
                </div>
                <Link
                  v-for="companion in activeCompanions"
                  :key="companion.id"
                  class="task-project-companion"
                  :to="`/task/${companion.id}`"
                  data-cursor="arrow"
                  data-sound="click"
                >
                  <span class="task-project-companion-avatar">{{ companion.id.slice(0, 2).toUpperCase() }}</span>
                  <span class="task-project-companion-main">
                    <strong>{{ companion.progress.current_title || companion.course_url }}</strong>
                    <small>{{ companion.progress.current_percent || 0 }}% · {{ companion.progress.current_status || "运行中" }}</small>
                  </span>
                </Link>
              </div>
            </HologramBox>

            <HologramBox>
              <template #title>任务信息</template>
              <div class="task-project-details">
                <div class="task-project-row">
                  <span class="task-project-label">课程</span>
                  <span class="task-project-value task-project-value-mono">{{ task.course_url }}</span>
                </div>
                <div class="task-project-row">
                  <span class="task-project-label">创建</span>
                  <span class="task-project-value">{{ new Date(task.created_at).toLocaleString("zh-CN") }}</span>
                </div>
                <div class="task-project-row">
                  <span class="task-project-label">扫描轮次</span>
                  <span class="task-project-value">{{ task.progress.scan_round }}</span>
                </div>
                <div v-if="task.error_message" class="task-project-row">
                  <span class="task-project-label">错误</span>
                  <span class="task-project-value task-project-value-error">{{ task.error_message }}</span>
                </div>
              </div>
            </HologramBox>
          </div>
        </div>

        <div class="task-project-row-bottom">
          <div class="task-project-metrics-row">
            <div class="task-project-metric-card">
              <strong>{{ task.progress.stats.videos }}</strong>
              <span>视频总数</span>
              <div class="task-project-metric-bar">
                <div class="task-project-metric-bar-fill" :style="{ width: `${Math.min(100, (task.progress.completed_count / Math.max(task.progress.stats.videos, 1)) * 100)}%` }"></div>
              </div>
            </div>
            <div class="task-project-metric-card">
              <strong>{{ task.progress.stats.pending }}</strong>
              <span>待刷</span>
              <div class="task-project-metric-bar">
                <div class="task-project-metric-bar-fill task-project-metric-bar-fill--pending" :style="{ width: `${Math.min(100, (task.progress.stats.pending / Math.max(task.progress.stats.videos, 1)) * 100)}%` }"></div>
              </div>
            </div>
            <div class="task-project-metric-card">
              <strong>{{ task.progress.completed_count }}</strong>
              <span>已完成</span>
              <div class="task-project-metric-bar">
                <div class="task-project-metric-bar-fill task-project-metric-bar-fill--done" :style="{ width: `${Math.min(100, (task.progress.completed_count / Math.max(task.progress.stats.videos, 1)) * 100)}%` }"></div>
              </div>
            </div>
          </div>

          <div v-if="task.progress.pending_titles.length > 0" class="task-project-panel">
            <HologramBox>
              <template #title>待刷队列 · {{ task.progress.pending_titles.length }}</template>
              <div class="task-project-queue">
                <div
                  v-for="(title, index) in task.progress.pending_titles.slice(0, 8)"
                  :key="title + index"
                  class="task-project-queue-item"
                  :class="{ 'task-project-queue-item-clickable': task.status === 'running' }"
                  @click="task.status === 'running' && handleSelectVideo(title)"
                  title="点击切换到此视频播放"
                >
                  <span class="task-project-queue-index">{{ String(index + 1).padStart(2, '0') }}</span>
                  <div class="task-project-queue-main">
                    <span class="task-project-queue-title">{{ title }}</span>
                    <span v-if="switchingToTitle === title" class="task-project-queue-switching">切换中...</span>
                  </div>
                </div>
                <div v-if="task.progress.pending_titles.length > 8" class="task-project-queue-more">
                  + 还有 {{ task.progress.pending_titles.length - 8 }} 个待处理视频
                </div>
              </div>
            </HologramBox>
          </div>

          <div class="task-project-panel task-project-panel--full">
            <HologramBox footer>
              <template #title>实时日志</template>
              <div ref="logListRef" class="task-project-logs">
                <div v-if="task.progress.logs.length === 0" class="task-project-empty-inline">暂无日志</div>
                <div v-for="(log, index) in task.progress.logs" :key="log + index" class="task-project-log">
                  <span class="task-project-log-time">{{ String(index).padStart(3, '0') }}</span>
                  {{ log }}
                </div>
              </div>
            </HologramBox>
          </div>
        </div>
      </div>
    </template>
  </Layout>
</template>

<style scoped lang="scss">
.task-project {
  color: var(--color-text-400);
  padding-top: calc(var(--height-header) + 24px);
  padding-bottom: var(--space-xxxl);
  min-height: 100vh;
  background:
    linear-gradient(180deg, #fff8ed 0%, var(--color-background-400) 46%, #e6d7c0 100%);
}

.task-project::before {
  content: "";
  position: fixed;
  inset: 0;
  z-index: -1;
  pointer-events: none;
  background:
    radial-gradient(circle at 12% 6%, rgba(220, 233, 207, 0.78), transparent 30%),
    radial-gradient(circle at 82% 12%, rgba(244, 223, 168, 0.72), transparent 34%),
    repeating-linear-gradient(135deg, rgba(45, 42, 36, 0.025) 0 1px, transparent 1px 16px);
}

.task-project-empty {
  min-height: 60vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-sm);
  font-family: "ProFontWindows";
  font-size: var(--font-size-lg);
  color: var(--color-text-300);
  letter-spacing: 0;
}

.task-project-empty-pulse {
  font-size: var(--font-size-title-md);
  display: inline-block;
  animation: spin-slow 3s linear infinite;
}

.task-project-empty-inline {
  min-height: 100px;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0.4;
}

.task-project-hero {
  row-gap: var(--space-lg);
  padding: 0 var(--space-outer) var(--space-xl);
}

.task-project-title-block {
  grid-column: 1 / 13;

  @include mixins.mq("lg") {
    grid-column: 2 / 8;
  }
}

.task-project-kicker {
  font-family: "ProFontWindows";
  color: var(--color-text-300);
  letter-spacing: 0;
  font-size: var(--font-size-sm);
  margin-bottom: var(--space-sm);
  width: fit-content;
  padding: 6px 12px;
  border-radius: 999px;
  border: 1px solid rgba(45, 42, 36, 0.1);
  background: rgba(255, 252, 246, 0.74);
  box-shadow: 0 10px 24px rgba(45, 42, 36, 0.08);
}

.task-project-title {
  font-size: var(--font-size-title-xl);
  line-height: var(--line-height-title);
  font-weight: 900;
  letter-spacing: 0;
  color: var(--color-text-400);

  @include mixins.mq("md") {
    font-size: var(--font-size-title-xxl);
  }
}

.task-project-copy {
  margin-top: var(--space-sm);
  color: var(--color-text-300);
  font-size: var(--font-size-lg);
}

.task-project-actions {
  grid-column: 1 / 13;
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
  align-items: center;

  @include mixins.mq("lg") {
    grid-column: 9 / 12;
    justify-content: flex-end;
    align-content: flex-start;
  }
}

.task-project-link {
  font-family: "ProFontWindows";
  font-size: var(--font-size-sm);
  color: var(--color-text-300);
  letter-spacing: 0;
  opacity: 0.6;

  &--live {
    color: #0f996d;
    opacity: 1;
  }
}

.task-project-button {
  border: 1px solid rgba(45, 42, 36, 0.1);
  border-radius: 999px;
  padding: 8px 18px;
  font-family: "ProFontWindows";
  font-size: var(--font-size-sm);
  font-weight: 700;
  cursor: pointer;
  letter-spacing: 0;
  color: #fffaf0;
  transition: all 0.2s ease;

  &-warning {
    background: #d69a3a;
    border-color: rgba(214, 154, 58, 0.4);
    &:hover { box-shadow: 0 10px 20px rgba(214, 154, 58, 0.2); transform: translateY(-1px); }
  }

  &-danger {
    background: #cf7c5b;
    border-color: rgba(207, 124, 91, 0.4);
    &:hover { box-shadow: 0 10px 20px rgba(207, 124, 91, 0.2); transform: translateY(-1px); }
  }
}

.task-project-dashboard {
  display: flex;
  flex-direction: column;
  gap: var(--space-xl);
  padding: 0 var(--space-outer);
}

.task-project-row-top {
  display: grid;
  grid-template-columns: 1fr;
  gap: var(--space-lg);

  @include mixins.mq("lg") {
    grid-template-columns: 7fr 5fr;
  }
}

.task-project-row-bottom {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
}

.task-project-panel {
  &--water {
    min-width: 0;
  }

  &--side {
    display: flex;
    flex-direction: column;
    gap: var(--space-md);
  }

  &--full {
    width: 100%;
  }
}

.task-project-metrics-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--space-md);
}

.task-project-metric-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-xxs);
  padding: var(--space-md);
  border: 1px solid rgba(45, 42, 36, 0.1);
  border-radius: var(--radius-lg);
  background:
    linear-gradient(180deg, rgba(255, 252, 246, 0.88), rgba(244, 235, 221, 0.76));
  box-shadow:
    0 14px 30px rgba(45, 42, 36, 0.1),
    inset 0 1px 0 rgba(255, 255, 255, 0.7);
  text-align: center;

  strong {
    font-family: "ProFontWindows";
    font-size: var(--font-size-title-md);
    color: var(--color-text-400);
    font-weight: 800;
  }

  span {
    font-family: "ProFontWindows";
    font-size: var(--font-size-xs);
    color: var(--color-text-300);
    letter-spacing: 0;
    opacity: 0.6;
  }
}

.task-project-metric-bar {
  margin-top: var(--space-xxs);
  height: 3px;
  border-radius: 999px;
  background: rgba(45, 42, 36, 0.08);
  overflow: hidden;

  &-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #7c9b65, #d69a3a);
    transition: width 0.6s ease;

    &--pending { background: #d69a3a; }
    &--done    { background: #0f996d; }
  }
}

.task-project-tank-wrap {
  display: grid;
  grid-template-columns: 120px 1fr;
  gap: var(--space-md);
  align-items: center;
  padding: var(--space-sm) var(--space-md) var(--space-md);
}

.task-project-tank {
  height: 200px;
  border: 1px solid rgba(45, 42, 36, 0.12);
  border-radius: 34px 34px 22px 22px;
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  background:
    linear-gradient(180deg, rgba(255, 252, 246, 0.9), rgba(236, 226, 211, 0.86));
  box-shadow:
    inset 0 -18px 28px rgba(45, 42, 36, 0.08),
    0 14px 28px rgba(45, 42, 36, 0.1);

  strong {
    position: relative;
    z-index: 3;
    color: var(--color-text-400);
    font-family: "ProFontWindows";
    font-size: var(--font-size-title-sm);
  }
}

.task-project-water {
  position: absolute;
  bottom: 0;
  left: 0;
  width: 100%;
  min-height: 6%;
  height: var(--task-water);
  background: linear-gradient(to top, rgba(124, 155, 101, 0.9) 0%, rgba(220, 233, 207, 0.72) 64%, rgba(255, 252, 246, 0.34) 100%);
  transition: height 0.6s cubic-bezier(0.16, 1, 0.3, 1);
}

.task-project-wave {
  position: absolute;
  left: -20%;
  bottom: calc(var(--task-water) - 6px);
  width: 140%;
  height: 20px;
  border-radius: 45%;
  background: rgba(255, 252, 246, 0.52);
  animation: task-wave 2.5s ease-in-out infinite;
}

@keyframes task-wave {
  0%, 100% { transform: translateY(0) scaleX(1) rotate(0deg); }
  50% { transform: translateY(-5px) scaleX(0.82) rotate(2deg); }
}

.tank-bubble {
  position: absolute;
  bottom: -10px;
  border-radius: 50%;
  background: rgba(255, 252, 246, 0.62);
  z-index: 2;
  animation: bubble-rise linear infinite;
  pointer-events: none;
}

@keyframes bubble-rise {
  0%   { transform: translateY(0) scale(1); opacity: 0.6; }
  60%  { opacity: 0.3; }
  100% { transform: translateY(-220px) scale(0.4); opacity: 0; }
}

.task-project-tank-copy {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  color: var(--color-text-400);
}

.task-project-label-sm {
  font-family: "ProFontWindows";
  font-size: 10px;
  letter-spacing: 0;
  color: var(--color-text-300);
  opacity: 0.7;
}

.task-project-current-inline {
  display: flex;
  flex-direction: column;
  gap: var(--space-xxs);

  strong {
    color: var(--color-text-400);
    font-size: var(--font-size-md);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  p { margin: 0; opacity: 0.5; font-size: var(--font-size-sm); }
}

.task-project-current-meta {
  display: flex;
  gap: 4px;
  font-family: "ProFontWindows";
  font-size: var(--font-size-xs);
  opacity: 0.6;
  flex-wrap: wrap;
}

.task-project-sep {
  opacity: 0.4;
}

.task-project-status-hint {
  font-size: var(--font-size-sm);
  opacity: 0.4;
  margin: 0;
}

.task-project-companions {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-md) var(--space-md);
}

.task-project-companion {
  display: grid;
  grid-template-columns: 36px 1fr;
  gap: var(--space-sm);
  align-items: center;
  padding: var(--space-xs);
  border: 1px solid rgba(45, 42, 36, 0.1);
  border-radius: var(--radius-md);
  background: rgba(255, 255, 255, 0.34);
  color: var(--color-text-400);
  text-decoration: none;
  transition: border-color 0.2s, background 0.2s;

  &:hover {
    border-color: rgba(124, 155, 101, 0.38);
    background: rgba(255, 255, 255, 0.56);
  }
}

.task-project-companion-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(140deg, #dce9cf, #7c9b65);
  color: var(--color-white-400);
  font-family: "ProFontWindows";
  font-size: var(--font-size-sm);
  font-weight: 700;
}

.task-project-companion-main {
  min-width: 0;
  display: flex;
  flex-direction: column;

  strong,
  small {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  small {
    color: var(--color-text-300);
    opacity: 0.6;
  }
}

.task-project-companion-empty {
  padding: var(--space-sm) 0;
  opacity: 0.5;
  font-size: var(--font-size-sm);
}

.task-project-details {
  padding: var(--space-sm) var(--space-md) var(--space-md);
}

.task-project-row {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 0;
  border-bottom: 1px solid rgba(45, 42, 36, 0.08);

  &:last-child { border-bottom: none; }
}

.task-project-label {
  font-family: "ProFontWindows";
  font-size: var(--font-size-xs);
  color: var(--color-text-300);
  opacity: 0.6;
  letter-spacing: 0;
}

.task-project-value {
  color: var(--color-text-400);
  font-size: var(--font-size-sm);

  &-mono {
    font-family: "ProFontWindows";
    word-break: break-all;
    font-size: var(--font-size-xs);
    opacity: 0.7;
  }

  &-error {
    color: #c45f51;
  }
}

.task-project-queue {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: var(--space-sm) var(--space-md) var(--space-md);
}

.task-project-queue-item {
  display: grid;
  grid-template-columns: 32px 1fr;
  gap: var(--space-sm);
  align-items: center;
  padding: 6px 8px;
  border-radius: var(--radius-sm);
  transition: background 0.2s;

  &-clickable {
    cursor: pointer;

    &:hover {
      background: rgba(124, 155, 101, 0.12);
    }
  }
}

.task-project-queue-index {
  font-family: "ProFontWindows";
  font-size: var(--font-size-xs);
  color: var(--color-text-300);
  opacity: 0.5;
}

.task-project-queue-main {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex: 1;
  min-width: 0;
}

.task-project-queue-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: var(--font-size-sm);
  color: var(--color-text-400);
}

.task-project-queue-switching {
  font-family: "ProFontWindows";
  font-size: var(--font-size-xs);
  color: #d69a3a;
  animation: pulse-fade 1.5s ease-in-out infinite;
  flex-shrink: 0;
  margin-left: var(--space-sm);
}

@keyframes pulse-fade {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}

.task-project-queue-more {
  margin-top: var(--space-xs);
  font-family: "ProFontWindows";
  font-size: var(--font-size-xs);
  opacity: 0.4;
  padding: 0 8px;
}

.task-project-logs {
  max-height: 400px;
  overflow: auto;
  display: flex;
  flex-direction: column;
  padding: var(--space-sm) var(--space-md) var(--space-md);
}

.task-project-log {
  font-family: "ProFontWindows";
  font-size: var(--font-size-sm);
  color: var(--color-text-400);
  white-space: pre-wrap;
  word-break: break-word;
  padding: 2px 0;
  border-bottom: 1px solid rgba(45, 42, 36, 0.06);
  display: flex;
  gap: var(--space-sm);
}

.task-project-log-time {
  color: var(--color-text-300);
  opacity: 0.35;
  flex-shrink: 0;
}

/* ── Keyframes ───────────────────────────── */
@keyframes spin-slow {
  from { transform: rotate(0deg); }
  to   { transform: rotate(360deg); }
}
</style>
