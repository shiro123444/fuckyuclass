<script setup lang="ts">
import { onMounted, onUnmounted, ref, computed } from "vue";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import gsap from "gsap";

import Link from "./Link.vue";
import StatusBadge from "./StatusBadge.vue";

import type { Task } from "../types/task";

const props = defineProps<{ task: Task }>();

const cardRef = ref<HTMLDivElement | null>(null);
const posterRef = ref<HTMLDivElement | null>(null);
let timeline: gsap.core.Timeline | null = null;

function shortenUrl(url: string) {
  try {
    const parsed = new URL(url);
    const id = parsed.pathname.split("/").pop() || "";
    return `${parsed.hostname}/.../${id}`;
  } catch {
    return url.length > 40 ? `${url.slice(0, 37)}...` : url;
  }
}

function formatTime(iso: string) {
  return new Date(iso).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" });
}

const completion = computed(() => {
  const total = props.task.progress.stats.videos || 0;
  if (!total) return 0;
  const finished = Math.min(total, (props.task.progress.stats.finished || 0) + props.task.progress.completed_count);
  return Math.round((finished / total) * 100);
});

const statusCopy = computed(() => {
  if (props.task.status === "running") {
    return props.task.progress.current_title || "正在初始化任务";
  }
  if (props.task.status === "queued") {
    return props.task.queue_position > 0
      ? `排队中 · 前面还有 ${props.task.queue_position - 1} 个任务`
      : "排队中";
  }
  if (props.task.status === "completed") return "任务已完成";
  if (props.task.status === "failed") return props.task.error_message || "任务失败";
  if (props.task.status === "cancelled") return "任务已取消";
  return "等待调度";
});

const statusAccent = computed(() => {
  switch (props.task.status) {
    case "running":   return { glow: "rgba(124,155,101,0.35)", border: "rgba(124,155,101,0.55)", bg: "rgba(124,155,101,0.14)" };
    case "completed": return { glow: "rgba(15,153,109,0.30)", border: "rgba(15,153,109,0.48)", bg: "rgba(15,153,109,0.12)" };
    case "failed":    return { glow: "rgba(207,124,91,0.32)", border: "rgba(207,124,91,0.52)", bg: "rgba(207,124,91,0.14)" };
    case "queued":    return { glow: "rgba(214,154,58,0.32)", border: "rgba(214,154,58,0.52)", bg: "rgba(214,154,58,0.14)" };
    default:          return { glow: "rgba(103,114,124,0.25)", border: "rgba(103,114,124,0.45)", bg: "transparent" };
  }
});

onMounted(() => {
  if (!cardRef.value || ScrollTrigger.isInViewport(cardRef.value)) return;

  timeline = gsap.timeline({
    scrollTrigger: {
      trigger: cardRef.value,
      start: "top bottom",
    },
  });
  timeline.fromTo(cardRef.value, { opacity: 0, y: 48 }, { opacity: 1, y: 0, duration: 0.55, ease: "power2.out" }, 0);
  timeline.fromTo(posterRef.value, { scale: 1.08 }, { scale: 1, duration: 0.55, ease: "power2.out" }, 0);
});

onUnmounted(() => {
  timeline?.kill();
  timeline = null;
});
</script>

<template>
  <Link :to="`/task/${task.id}`" class="task-card" data-cursor="arrow" data-sound="click">
    <div ref="cardRef" class="task-card-shell">
      <!-- Poster -->
      <div class="task-card-top">
        <div
          ref="posterRef"
          class="task-card-poster"
          :class="`task-card-poster--${task.status}`"
        >
          <div class="task-card-poster-grid"></div>
          <div class="task-card-shade"></div>
          <div class="task-card-poster-content">
            <div class="task-card-poster-head">
              <StatusBadge :status="task.status" />
              <span class="task-card-time">{{ formatTime(task.created_at) }}</span>
            </div>
            <div class="task-card-poster-main">
              <span class="task-card-id">任务 {{ task.id.slice(0, 6).toUpperCase() }}</span>
              <strong class="task-card-percent">{{ completion }}<small>%</small></strong>
            </div>
            <div class="task-card-progress">
              <div
                class="task-card-progress-fill"
                :style="{ width: `${completion}%`, boxShadow: `0 0 10px ${statusAccent.glow}` }"
              ></div>
            </div>
            <div v-if="task.status === 'queued'" class="task-card-queue-ribbon">
              <span>队列 #{{ task.queue_position || "?" }}</span>
              <span class="task-card-queue-dots"><i></i><i></i><i></i></span>
            </div>
          </div>
        </div>
        <!-- Corner glows -->
        <div class="task-card-corners" aria-hidden="true">
          <span class="task-card-corner task-card-corner--tl"></span>
          <span class="task-card-corner task-card-corner--tr"></span>
          <span class="task-card-corner task-card-corner--bl"></span>
          <span class="task-card-corner task-card-corner--br"></span>
        </div>
      </div>

      <!-- Content -->
      <div class="task-card-content">
        <h3 class="task-card-title">{{ shortenUrl(task.course_url) }}</h3>
        <p class="task-card-description">{{ statusCopy }}</p>
        <div class="task-card-stats">
          <span class="task-card-stat">
            视频 {{ task.progress.stats.videos || 0 }}
          </span>
          <span class="task-card-stat">
            待刷 {{ task.progress.stats.pending || 0 }}
          </span>
          <span class="task-card-stat">
            完成 {{ task.progress.completed_count }}
          </span>
        </div>
      </div>
    </div>
  </Link>
</template>

<style lang="scss" scoped>
.task-card {
  --card-glow: rgba(45, 42, 36, 0.12);
  --card-border: rgba(45, 42, 36, 0.12);
  position: relative;
  display: block;
  color: inherit;
  text-decoration: none;
  border-radius: var(--radius-lg);
  transition: transform 0.3s cubic-bezier(0.16, 1, 0.3, 1),
              box-shadow 0.3s ease;

  @include mixins.hover {
    &:hover {
      transform: translateY(-4px);

      .task-card-corners .task-card-corner {
        border-color: rgba(124, 155, 101, 0.52);
        box-shadow: 0 0 0 4px rgba(124, 155, 101, 0.08);
      }
    }
  }
}

.task-card-shell {
  display: flex;
  flex-direction: column;
  border-radius: var(--radius-lg);
  border: 1px solid var(--card-border);
  background: linear-gradient(
    180deg,
    rgba(255, 252, 246, 0.88) 0%,
    rgba(245, 239, 230, 0.96) 100%
  );
  backdrop-filter: blur(12px);
  overflow: hidden;
  transition: border-color 0.3s ease, box-shadow 0.3s ease;

  .task-card:hover & {
    border-color: rgba(45, 42, 36, 0.18);
    box-shadow:
      0 16px 34px rgba(45, 42, 36, 0.14),
      0 2px 0 rgba(255, 255, 255, 0.78) inset,
      inset 0 -10px 18px rgba(45, 42, 36, 0.04);
  }
}

/* ── Poster ─────────────────────────────── */
.task-card-top {
  aspect-ratio: 16 / 9;
  position: relative;
  overflow: hidden;
}

.task-card-poster {
  --poster-front: #dce9cf;
  --poster-back: #7c9b65;
  --progress-color: #50643e;
  height: 100%;
  position: relative;
  overflow: hidden;

  &::before {
    content: "";
    position: absolute;
    inset: 0;
    z-index: 0;
    background:
      linear-gradient(145deg, rgba(255, 252, 246, 0.62), transparent 40%),
      linear-gradient(160deg, var(--poster-front), var(--poster-back));
  }

  &--completed {
    --poster-front: #ddedd8;
    --poster-back: #0f996d;
    --progress-color: #0f7f5c;
  }

  &--failed {
    --poster-front: #f3d8ca;
    --poster-back: #cf7c5b;
    --progress-color: #a9573c;
  }

  &--queued {
    --poster-front: #f4dfa8;
    --poster-back: #d69a3a;
    --progress-color: #8f641e;
  }

  &--pending,
  &--cancelled {
    --poster-front: #ece2d3;
    --poster-back: #a9b0b7;
    --progress-color: #67727c;
  }
}

.task-card-poster-grid {
  position: absolute;
  inset: 0;
  z-index: 1;
  background:
    linear-gradient(135deg, rgba(255, 255, 255, 0.34), transparent 34%),
    repeating-linear-gradient(135deg, rgba(45, 42, 36, 0.04) 0 1px, transparent 1px 16px);
  opacity: 0.55;
}

.task-card-shade {
  position: absolute;
  inset: 0;
  z-index: 2;
  pointer-events: none;
  background:
    linear-gradient(180deg, transparent 0%, rgba(45, 42, 36, 0.12) 100%),
    linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.28), transparent);
}

.task-card-poster-content {
  position: absolute;
  inset: 0;
  z-index: 3;
  padding: var(--space-md);
  display: flex;
  justify-content: space-between;
  flex-direction: column;
  color: var(--color-text-400);
}

.task-card-poster-head,
.task-card-poster-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
}

.task-card-id,
.task-card-time {
  font-family: "ProFontWindows";
  font-size: var(--font-size-xs);
  letter-spacing: 0.1em;
  opacity: 0.7;
  color: rgba(45, 42, 36, 0.72);
}

.task-card-percent {
  font-size: var(--font-size-title-lg);
  line-height: 1;
  font-weight: 800;
  font-family: "ProFontWindows";
  letter-spacing: 0.02em;

  small {
    font-size: 0.45em;
    opacity: 0.6;
    margin-left: 2px;
    font-weight: 400;
  }
}

.task-card-progress {
  height: 3px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.38);
  overflow: hidden;
}

.task-card-progress-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--progress-color), color-mix(in srgb, var(--progress-color) 58%, #fff));
  transition: width 0.6s cubic-bezier(0.16, 1, 0.3, 1);
}

.task-card-queue-ribbon {
  display: inline-flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  width: fit-content;
  max-width: 100%;
  padding: 6px 10px;
  border-radius: 999px;
  background: rgba(255, 250, 240, 0.76);
  border: 1px solid rgba(143, 100, 30, 0.16);
  color: #8f641e;
  font-size: var(--font-size-xs);
  font-weight: 900;
  box-shadow: 0 8px 16px rgba(45, 42, 36, 0.1);
  animation: queue-ribbon-float 1.8s ease-in-out infinite;
}

.task-card-queue-dots {
  display: inline-flex;
  gap: 3px;
  flex-shrink: 0;

  i {
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: #d69a3a;
    animation: queue-ribbon-dot 1s ease-in-out infinite;

    &:nth-child(2) { animation-delay: 0.13s; }
    &:nth-child(3) { animation-delay: 0.26s; }
  }
}

/* ── Corners ─────────────────────────────── */
.task-card-corners {
  position: absolute;
  inset: 0;
  pointer-events: none;
  z-index: 5;
}

.task-card-corner {
  position: absolute;
  width: 16px;
  height: 16px;
  border-color: rgba(255, 255, 255, 0.42);
  border-style: solid;
  transition: border-color 0.3s ease, box-shadow 0.3s ease;

  &--tl { top: 6px; left: 6px;   border-width: 1px 0 0 1px; border-radius: 2px 0 0 0; }
  &--tr { top: 6px; right: 6px;  border-width: 1px 1px 0 0; border-radius: 0 2px 0 0; }
  &--bl { bottom: 6px; left: 6px;  border-width: 0 0 1px 1px; border-radius: 0 0 0 2px; }
  &--br { bottom: 6px; right: 6px; border-width: 0 1px 1px 0; border-radius: 0 0 2px 0; }
}

/* ── Content ─────────────────────────────── */
.task-card-content {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-md) var(--space-md);
}

.task-card-title {
  font-family: "ProFontWindows";
  font-size: var(--font-size-sm);
  font-weight: 600;
  color: var(--color-text-400);
  letter-spacing: 0;
  word-break: break-all;
}

.task-card-description {
  font-size: var(--font-size-sm);
  color: var(--color-text-300);
  line-height: 1.5;
  min-height: calc(var(--font-size-sm) * 1.5 * 2);
}

.task-card-stats {
  display: flex;
  gap: var(--space-md);
  font-size: var(--font-size-xs);
  color: var(--color-text-300);
  opacity: 0.92;
  flex-wrap: wrap;
}

.task-card-stat {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  border-radius: 999px;
  background: rgba(45, 42, 36, 0.055);
}

@keyframes queue-ribbon-float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-4px); }
}

@keyframes queue-ribbon-dot {
  0%, 100% { opacity: 0.35; transform: translateY(0); }
  50% { opacity: 1; transform: translateY(-2px); }
}
</style>
