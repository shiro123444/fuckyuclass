<script setup lang="ts">
import { computed, onMounted, watch } from "vue";

import TaskCard from "../../../components/TaskCard.vue";
import NotchSection from "../../../components/NotchSection.vue";
import Banner from "../../../components/Banner.vue";

import type { QueueInfo, Task } from "../../../types/task";

const props = defineProps<{
  tasks: Task[];
  queueInfo: QueueInfo | null;
  loading: boolean;
}>();

const emit = defineEmits<{
  (e: "loaded"): void;
}>();

onMounted(() => {
  emit("loaded");
});

watch(
  () => props.loading,
  (loading) => {
    if (!loading) {
      emit("loaded");
    }
  },
  { immediate: true },
);

const queueSlots = computed(() => {
  const max = Math.max(props.queueInfo?.max_concurrent || 3, 1);
  const running = Math.min(props.queueInfo?.running || 0, max);
  return Array.from({ length: max }, (_, index) => ({
    id: index,
    active: index < running,
  }));
});

const myQueuedTasks = computed(() => {
  if (props.queueInfo?.my_queue?.length) return props.queueInfo.my_queue;
  return props.tasks
    .filter((task) => task.status === "queued")
    .sort((a, b) => a.queue_position - b.queue_position)
    .slice(0, 8)
    .map((task) => ({
      id: task.id,
      course_url: task.course_url,
      status: task.status,
      queue_position: task.queue_position,
      created_at: task.created_at,
    }));
});

const queueTitle = computed(() => {
  if (props.queueInfo?.my_running) return "你的任务正在运行";
  if (props.queueInfo?.my_next_position) return `你在队列第 ${props.queueInfo.my_next_position} 位`;
  if (props.queueInfo?.queued) return "全站队列正在等待空位";
  return "队列空闲";
});

const queueSubtitle = computed(() => {
  const info = props.queueInfo;
  if (!info) return "正在读取队列状态";
  if (info.my_running) return `当前有 ${info.running}/${info.max_concurrent} 个运行槽位在工作，你的任务已进入执行阶段`;
  if (info.my_next_position) {
    const ahead = Math.max(info.my_next_position - 1, 0);
    return ahead > 0 ? `前面还有 ${ahead} 个任务，空出运行槽位后会自动开始` : "下一个空位会优先启动你的任务";
  }
  return `当前运行 ${info.running}/${info.max_concurrent}，等待 ${info.queued} 个任务`;
});

function shortenUrl(url: string) {
  try {
    const parsed = new URL(url);
    const id = parsed.pathname.split("/").filter(Boolean).pop() || "";
    return `${parsed.hostname}${id ? `/.../${id}` : ""}`;
  } catch {
    return url.length > 34 ? `${url.slice(0, 31)}...` : url;
  }
}
</script>

<template>
  <div class="projects">
    <!-- Top glow seam — joins 3D scene to this section -->
    <div class="projects-seam"></div>

    <NotchSection class="projects-notch-start" />
    <NotchSection class="projects-notch-end" />

    <div class="grid">
      <div class="projects-title">
        <Banner class="projects-title-banner" copy="课程任务" size="sm" animated />
        <h2 class="projects-title-copy">任务看板</h2>
        <p class="projects-title-sub">当前共有 {{ tasks.length }} 个课程任务</p>
      </div>
    </div>

    <div class="grid">
      <div class="projects-queue" :class="{ 'projects-queue-active': queueInfo?.my_running || queueInfo?.my_queued }">
        <div class="projects-queue-main">
          <div class="projects-queue-icon" aria-hidden="true">
            <span></span>
            <span></span>
            <span></span>
          </div>
          <div class="projects-queue-copy">
            <span class="projects-queue-kicker">排队队列</span>
            <h3>{{ queueTitle }}</h3>
            <p>{{ queueSubtitle }}</p>
          </div>
        </div>

        <div class="projects-queue-side">
          <div class="projects-queue-slots" :style="{ '--slot-count': queueSlots.length }">
            <span
              v-for="slot in queueSlots"
              :key="slot.id"
              class="projects-queue-slot"
              :class="{ active: slot.active }"
            ></span>
          </div>
          <div class="projects-queue-stats">
            <span>运行 {{ queueInfo?.running ?? 0 }}/{{ queueInfo?.max_concurrent ?? 3 }}</span>
            <span>等待 {{ queueInfo?.queued ?? 0 }}</span>
          </div>
        </div>

        <div v-if="myQueuedTasks.length" class="projects-queue-list">
          <div v-for="task in myQueuedTasks" :key="task.id" class="projects-queue-item">
            <span class="projects-queue-position">#{{ task.queue_position || "?" }}</span>
            <span class="projects-queue-name">{{ shortenUrl(task.course_url) }}</span>
            <span class="projects-queue-wait">
              <i></i><i></i><i></i>
            </span>
          </div>
        </div>
      </div>
    </div>

    <div class="grid">
      <div class="projects-cards">
        <div v-if="loading" class="projects-empty">
          <span class="projects-empty-block" aria-hidden="true"></span>
          <span>正在同步任务列表...</span>
        </div>
        <div v-else-if="tasks.length === 0" class="projects-empty">
          <span class="projects-empty-block projects-empty-block--idle" aria-hidden="true"></span>
          <span>暂无活动任务</span>
          <span class="projects-empty-hint">点击桌面屏幕进入电脑界面后即可发起新任务</span>
        </div>
        <TaskCard v-else v-for="task in tasks" :key="task.id" :task="task" />
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.projects {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  position: relative;
  width: 100%;
  gap: var(--space-xl);
  padding-left: var(--space-outer);
  padding-right: var(--space-outer);
  background:
    linear-gradient(180deg, var(--color-background-400) 0%, #efe3d2 52%, #e4d5bf 100%),
    repeating-linear-gradient(135deg, rgba(45, 42, 36, 0.025) 0 1px, transparent 1px 14px);
  min-height: calc(var(--lvh) * 100 + var(--radius-xxl));
  padding-top: 96px;
  padding-bottom: 96px;

  @include mixins.mq("md") {
    padding-top: 144px;
    padding-bottom: 144px;
    gap: var(--space-xxl);
  }

  @include mixins.mq("lg") {
    gap: var(--space-xxxl);
  }

  /* ── Seam glow connecting 3D scene ────── */
  &-seam {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 1px;
    background: linear-gradient(90deg, transparent 0%, rgba(124, 155, 101, 0.28) 50%, transparent 100%);
    box-shadow: 0 -1px 10px rgba(45, 42, 36, 0.06);
    z-index: 2;
  }

  &-title {
    position: relative;
    padding-top: var(--space-md);
    grid-column: 1 / 13;

    @include mixins.mq("md") {
      grid-column: 1 / 10;
    }

    @include mixins.mq("lg") {
      grid-column: 3 / 8;
    }

    &-copy {
      font-weight: 900;
      letter-spacing: 0;
      font-size: var(--font-size-title-md);
      color: var(--color-text-400);

      @include mixins.mq("sm") {
        font-size: var(--font-size-title-lg);
      }

      @include mixins.mq("xl") {
        font-size: var(--font-size-title-xl);
      }
    }

    &-sub {
      margin-top: var(--space-xs);
      font-size: var(--font-size-sm);
      color: var(--color-text-300);
      letter-spacing: 0;
    }

    &-banner {
      position: absolute;
      top: 0;
      left: -8px;
      transform: translate(0, -20%) rotate(-4deg);

      @include mixins.mq("lg") {
        left: -16px;
        transform: translate(0, -20%) rotate(-6deg);
      }
    }
  }

  &-notch {
    &-start {
      position: absolute;
      top: 0;
      left: 0;
      transform: translateY(-100%);
      color: var(--color-background-400);
      --icon-color: var(--color-background-400);
      z-index: 3;
    }

    &-end {
      position: absolute;
      bottom: 0;
      left: 0;
      color: #e4d5bf;
      --icon-color: #e4d5bf;
    }
  }

  &-queue {
    grid-column: 1 / span 12;
    display: grid;
    grid-template-columns: 1fr;
    gap: var(--space-md);
    padding: clamp(16px, 2.6vw, 28px);
    border: 1px solid rgba(45, 42, 36, 0.11);
    border-radius: var(--radius-lg);
    background:
      linear-gradient(145deg, rgba(255, 252, 246, 0.92), rgba(244, 235, 221, 0.82)),
      radial-gradient(circle at 12% 15%, rgba(220, 233, 207, 0.62), transparent 34%);
    box-shadow:
      0 22px 48px rgba(45, 42, 36, 0.11),
      inset 0 1px 0 rgba(255, 255, 255, 0.78);
    overflow: hidden;
    position: relative;

    @include mixins.mq("md") {
      grid-column: 1 / span 12;
      grid-template-columns: minmax(0, 1fr) minmax(220px, 0.42fr);
      align-items: center;
    }

    @include mixins.mq("lg") {
      grid-column: 3 / span 8;
    }

    &::after {
      content: "";
      position: absolute;
      left: 0;
      right: 0;
      bottom: 0;
      height: 3px;
      background: linear-gradient(90deg, #7c9b65, #d69a3a, #cf7c5b);
      opacity: 0.7;
      transform-origin: left center;
      transform: scaleX(0.38);
      animation: queue-scan 2.8s ease-in-out infinite;
    }

    &-active::after {
      opacity: 1;
    }

    &-main {
      display: flex;
      align-items: center;
      gap: clamp(12px, 2vw, 20px);
      min-width: 0;
    }

    &-icon {
      width: clamp(52px, 8vw, 68px);
      height: clamp(48px, 7vw, 60px);
      display: flex;
      align-items: end;
      justify-content: center;
      gap: 5px;
      flex-shrink: 0;

      span {
        width: 13px;
        border-radius: 999px;
        background: linear-gradient(180deg, #fffaf0, #d69a3a);
        box-shadow:
          0 10px 18px rgba(45, 42, 36, 0.12),
          inset 0 1px 0 rgba(255, 255, 255, 0.72);
        animation: queue-bounce 1.4s ease-in-out infinite;

        &:nth-child(1) { height: 30px; background: linear-gradient(180deg, #fffaf0, #dce9cf, #7c9b65); }
        &:nth-child(2) { height: 44px; animation-delay: 0.12s; }
        &:nth-child(3) { height: 36px; background: linear-gradient(180deg, #fffaf0, #f1c6b2, #cf7c5b); animation-delay: 0.24s; }
      }
    }

    &-copy {
      min-width: 0;

      h3 {
        margin: 2px 0 0;
        color: var(--color-text-400);
        font-size: clamp(20px, 2.6vw, 30px);
        font-weight: 900;
        letter-spacing: 0;
      }

      p {
        margin-top: 4px;
        color: var(--color-text-300);
        font-size: var(--font-size-sm);
        line-height: 1.55;
      }
    }

    &-kicker {
      color: #8f641e;
      font-size: var(--font-size-xs);
      font-weight: 900;
      letter-spacing: 0;
    }

    &-side {
      display: flex;
      flex-direction: column;
      gap: var(--space-sm);
    }

    &-slots {
      --slot-count: 3;
      display: grid;
      grid-template-columns: repeat(var(--slot-count), minmax(0, 1fr));
      gap: 8px;
      min-height: 44px;
      padding: 6px;
      border-radius: 999px;
      border: 1px solid rgba(45, 42, 36, 0.1);
      background: rgba(255, 255, 255, 0.46);
    }

    &-slot {
      min-width: 0;
      border-radius: 999px;
      background: rgba(45, 42, 36, 0.08);
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.5);
      transition: background 0.2s ease, transform 0.2s ease;

      &.active {
        background: linear-gradient(90deg, #7c9b65, #d69a3a);
        animation: queue-slot 1.6s ease-in-out infinite;
      }
    }

    &-stats {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 8px;
      color: var(--color-text-300);
      font-size: var(--font-size-xs);
      font-weight: 800;
    }

    &-list {
      grid-column: 1 / -1;
      display: grid;
      grid-template-columns: 1fr;
      gap: 8px;

      @include mixins.mq("md") {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
    }

    &-item {
      min-width: 0;
      display: grid;
      grid-template-columns: auto minmax(0, 1fr) auto;
      align-items: center;
      gap: 10px;
      padding: 9px 12px;
      border-radius: 14px;
      background: rgba(255, 255, 255, 0.48);
      border: 1px solid rgba(45, 42, 36, 0.08);
      color: var(--color-text-300);
      animation: queue-item-in 0.38s ease both;
    }

    &-position {
      color: #8f641e;
      font-family: "ProFontWindows";
      font-size: var(--font-size-xs);
      font-weight: 900;
    }

    &-name {
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      font-size: var(--font-size-xs);
      color: var(--color-text-400);
    }

    &-wait {
      display: inline-flex;
      gap: 3px;

      i {
        width: 5px;
        height: 5px;
        border-radius: 50%;
        background: #d69a3a;
        animation: queue-dot 1.1s ease-in-out infinite;

        &:nth-child(2) { animation-delay: 0.14s; }
        &:nth-child(3) { animation-delay: 0.28s; }
      }
    }
  }

  &-cards {
    max-width: 100%;
    flex: 1;
    grid-column: 1 / span 12;
    display: grid;
    gap: var(--space-lg);
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));

    @include mixins.mq("md") {
      grid-column: 1 / span 12;
    }

    @include mixins.mq("lg") {
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      grid-column: 3 / span 8;
    }

    @include mixins.mq("xl") {
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
    }
  }

  &-empty {
    grid-column: 1 / -1;
    min-height: 260px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: var(--space-sm);
    border: 1px dashed rgba(45, 42, 36, 0.16);
    border-radius: var(--radius-xl);
    background:
      linear-gradient(180deg, rgba(255, 252, 246, 0.72), rgba(245, 239, 230, 0.54));
    color: var(--color-text-300);
    font-size: var(--font-size-md);
    letter-spacing: 0;
    padding: var(--space-xl);
    text-align: center;

    &-block {
      width: 62px;
      height: 48px;
      border-radius: 14px;
      background: linear-gradient(145deg, #fffaf0, #dce9cf 55%, #7c9b65);
      border: 1px solid rgba(45, 42, 36, 0.08);
      box-shadow:
        0 14px 24px rgba(45, 42, 36, 0.12),
        0 2px 0 rgba(255, 255, 255, 0.76) inset,
        0 -10px 16px rgba(45, 42, 36, 0.08) inset;
      display: inline-block;
      animation: float-soft 2.8s ease-in-out infinite;

      &--idle {
        background: linear-gradient(145deg, #fffaf0, #f3d89e 55%, #d69a3a);
      }
    }

    &-hint {
      font-size: var(--font-size-sm);
      opacity: 0.4;
      max-width: 360px;
    }
  }
}

@keyframes float-soft {
  0%, 100% { transform: translateY(0) rotate(-2deg); }
  50% { transform: translateY(-6px) rotate(2deg); }
}

@keyframes queue-bounce {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-5px); }
}

@keyframes queue-scan {
  0%, 100% { transform: scaleX(0.28); }
  45% { transform: scaleX(0.78); }
  70% { transform: scaleX(0.5); }
}

@keyframes queue-slot {
  0%, 100% { transform: scaleY(1); filter: saturate(1); }
  50% { transform: scaleY(0.82); filter: saturate(1.2); }
}

@keyframes queue-item-in {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes queue-dot {
  0%, 100% { opacity: 0.35; transform: translateY(0); }
  50% { opacity: 1; transform: translateY(-3px); }
}
</style>
