<script setup lang="ts">
import { computed, ref, watchEffect, onBeforeUnmount } from "vue";
import gsap from "gsap";
import AppearingText from "../../../components/AppearingText.vue";
import { BREAKPOINTS } from "../../../utils/sizes";
import { Vector3 } from "three";
import type { DashboardSummary } from "../../../types/dashboard";
import ProjectedElement from "../../../components/ProjectedElement.vue";
import { camera } from "../../../three/core/camera";

const point = new Vector3(0.75, 2.75, 6.75);

const wrapperRef = ref<HTMLDivElement | null>(null);
const timelines = ref<{ timeline: gsap.core.Timeline; delay: number }[]>([]);
let matchMedia: gsap.MatchMedia | null = null;

const props = defineProps<{
  summary: DashboardSummary;
  connected: boolean;
}>();

const emit = defineEmits<{
  "timeline:created": [timeline: gsap.core.Timeline];
}>();

watchEffect((onInvalidate) => {
  const wrapperEl = wrapperRef.value;
  if (!wrapperEl) return;

  if (matchMedia) {
    matchMedia.revert();
    matchMedia = null;
  }

  matchMedia = gsap.matchMedia();

  matchMedia.add(
    {
      isMobile: `(max-width: ${BREAKPOINTS.md - 1}px)`,
      isDesktop: `(min-width: ${BREAKPOINTS.md}px)`,
    },
    (context) => {
      const { conditions } = context;
      const { isMobile } = conditions as { isMobile: boolean; isDesktop: boolean };

      const tl = gsap.timeline({ paused: true });

      if (!isMobile) {
        tl.fromTo(
          wrapperEl,
          { clipPath: "inset(0% 100% 0% 0%)" },
          { clipPath: "inset(0% 0% 0% 0%)", duration: 0.4, ease: "none" },
          0,
        );
      } else {
        gsap.set(wrapperEl, { clipPath: "inset(0% 0% 0% 0%)" });
      }

      for (const item of timelines.value) {
        tl.add(() => {
          item.timeline.restart(true);
        }, item.delay + 0.25);
      }

      emit("timeline:created", tl);
      return () => tl.kill();
    },
  );

  onInvalidate(() => {
    if (matchMedia) {
      matchMedia.revert();
      matchMedia = null;
    }
  });
});

onBeforeUnmount(() => {
  matchMedia?.revert();
});

const handleTimelineCreated = (timeline: gsap.core.Timeline, delay: number) => {
  timelines.value = [...timelines.value, { timeline, delay }];
};

const handlePanelClick = () => {
  camera.zoomToPanel(point);
};

const queueSummary = computed(() => [
  { label: "等待", count: props.summary.totalTasks - props.summary.runningTasks - props.summary.completedTasks - props.summary.failedTasks - props.summary.cancelledTasks },
  { label: "运行", count: props.summary.runningTasks },
  { label: "完成", count: props.summary.completedTasks },
  { label: "失败", count: props.summary.failedTasks },
]);

const taskSlots = computed(() => {
  const slots = [];
  const running = props.summary.runningTasks;
  const pending = props.summary.totalTasks - running - props.summary.completedTasks - props.summary.failedTasks - props.summary.cancelledTasks;

  for (let i = 0; i < Math.min(running, 2); i++) {
    slots.push({ id: `RUN-${String(i + 1).padStart(3, "0")}`, status: "running", percent: Math.round(props.summary.overallPercent) });
  }
  for (let i = 0; i < Math.min(pending, 2); i++) {
    slots.push({ id: `PND-${String(i + 1).padStart(3, "0")}`, status: "pending", percent: 0 });
  }

  return slots.slice(0, 4);
});
</script>

<template>
  <ProjectedElement :point="point">
    <div ref="wrapperRef" class="panel-queue" @click="handlePanelClick" data-cursor="arrow">
      <div class="panel-queue-content">
        <div class="panel-queue-header">
          <span class="panel-queue-header-indicator"></span>
          <AppearingText
            text="任务队列"
            :steps="1"
            :duration="0.35"
            @timeline:created="(tl: gsap.core.Timeline) => handleTimelineCreated(tl, 0)"
          />
        </div>

        <div class="panel-queue-tasks" v-if="taskSlots.length > 0">
          <div
            v-for="(task, index) in taskSlots"
            :key="task.id"
            class="panel-queue-task"
            :class="`panel-queue-task--${task.status}`"
          >
            <span class="panel-queue-task-dot" :class="`panel-queue-task-dot--${task.status}`"></span>
            <span class="panel-queue-task-id">
              <AppearingText
                :text="task.id"
                :steps="1"
                :duration="0.3"
                @timeline:created="(tl: gsap.core.Timeline) => handleTimelineCreated(tl, 0.15 + index * 0.08)"
              />
            </span>
            <span class="panel-queue-task-percent">{{ task.percent }}%</span>
          </div>
        </div>

        <div class="panel-queue-summary">
          <div
            v-for="(item, index) in queueSummary"
            :key="item.label"
            class="panel-queue-summary-item"
          >
            <AppearingText
              :text="`${item.label}: ${item.count}`"
              :steps="1"
              :duration="0.3"
              @timeline:created="(tl: gsap.core.Timeline) => handleTimelineCreated(tl, 0.3 + index * 0.08)"
            />
          </div>
        </div>

        <div class="panel-scanline"></div>
      </div>
    </div>
  </ProjectedElement>
</template>

<style scoped lang="scss">
.panel-queue {
  --line-length: min(48px, calc(var(--svw) * 5));

  position: absolute;
  bottom: var(--count-height);
  width: calc(100% - var(--space-outer) * 2);
  left: var(--space-outer);
  pointer-events: auto;

  @include mixins.landscape {
    width: 480px;
    max-width: calc(var(--svw) * 37);
    padding-left: var(--line-length);
    position: relative;
    left: 0;
    bottom: 0;
    padding-top: 3px;
    transform: translate(0, -50%);
  }

  @include mixins.landscape-large {
    width: 380px;
    max-width: calc(var(--svw) * 36);
  }

  &::after,
  &::before {
    display: none;

    @include mixins.landscape {
      display: block;
    }
  }

  &::after {
    content: "";
    position: absolute;
    top: 50%;
    transform: translateY(-50%);
    left: 0;
    width: 11px;
    height: 11px;
    background-color: #cf7c5b;
    border-radius: 50%;
    box-shadow: 0 0 0 6px rgba(207, 124, 91, 0.12);
    animation: pulse-dot 2.8s ease-in-out infinite;
  }

  &::before {
    content: "";
    position: absolute;
    top: 50%;
    transform: translateY(-50%);
    left: 0;
    height: 0;
    border-top: var(--stroke-sm) solid rgba(207, 124, 91, 0.34);

    @include mixins.landscape {
      width: var(--line-length);
    }
  }

  &-content {
    border: 1px solid rgba(45, 42, 36, 0.12);
    border-radius: var(--radius-lg);
    background:
      linear-gradient(180deg, rgba(255, 252, 246, 0.9), rgba(244, 235, 221, 0.82)),
      radial-gradient(circle at 18% 0%, rgba(241, 198, 178, 0.72), transparent 38%);
    color: var(--color-text-400);
    box-shadow:
      0 16px 36px rgba(45, 42, 36, 0.12),
      inset 0 1px 0 rgba(255, 255, 255, 0.76);
    display: flex;
    flex-direction: column;
    gap: var(--space-sm);
    padding: var(--space-sm) var(--space-md);
    position: relative;
    overflow: hidden;
    transition: border-color 0.3s ease, box-shadow 0.3s ease;

    @include mixins.landscape {
      padding: var(--space-xs) var(--space-sm);
    }

    @include mixins.mq("md") {
      padding: var(--space-sm) var(--space-md);
    }

    &:hover {
      border-color: rgba(207, 124, 91, 0.36);
      box-shadow:
        0 20px 42px rgba(45, 42, 36, 0.15),
        inset 0 1px 0 rgba(255, 255, 255, 0.78);
    }
  }

  &-header {
    display: flex;
    align-items: center;
    gap: var(--space-xs);
    font-size: var(--font-size-sm);
    font-weight: 700;
    letter-spacing: 0;

    @include mixins.landscape {
      font-size: var(--font-size-sm);
    }

    @include mixins.landscape-large {
      font-size: var(--font-size-title-xxs);
    }

    &-indicator {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background-color: #cf7c5b;
      box-shadow: 0 0 0 5px rgba(207, 124, 91, 0.12);
      animation: pulse-dot 2.2s ease-in-out infinite;
    }
  }

  &-tasks {
    display: flex;
    flex-direction: column;
    gap: var(--space-xxs);
  }

  &-task {
    display: flex;
    align-items: center;
    gap: var(--space-xs);
    padding: 4px 8px;
    border-radius: var(--radius-sm);
    border: 1px solid rgba(45, 42, 36, 0.08);
    background: rgba(255, 255, 255, 0.32);
    transition: border-color 0.2s ease, background-color 0.2s ease;

    &:hover {
      border-color: rgba(207, 124, 91, 0.22);
      background-color: rgba(255, 255, 255, 0.52);
    }

    &-dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      flex-shrink: 0;

      &--running {
        background-color: #7c9b65;
        box-shadow: 0 0 0 4px rgba(124, 155, 101, 0.12);
        animation: blink-dot 2s ease-in-out infinite;
      }

      &--pending {
        background-color: #d69a3a;
        box-shadow: 0 0 0 4px rgba(214, 154, 58, 0.12);
      }
    }

    &-id {
      font-size: var(--font-size-sm);
      font-family: "ProFontWindows", monospace;
      letter-spacing: 0;
      flex: 1;
    }

    &-percent {
      font-size: var(--font-size-xs);
      font-family: "ProFontWindows", monospace;
      opacity: 0.7;
    }
  }

  &-summary {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-xs) var(--space-md);
    padding-top: var(--space-xxs);
    border-top: 1px solid rgba(45, 42, 36, 0.08);

    &-item {
      font-size: var(--font-size-sm);
      font-family: "ProFontWindows", monospace;
      letter-spacing: 0;
      opacity: 0.8;

      @include mixins.landscape {
        font-size: var(--font-size-xs);
      }

      @include mixins.landscape-large {
        font-size: var(--font-size-sm);
      }
    }
  }
}

.panel-scanline {
  display: none;
}

@keyframes pulse-dot {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

@keyframes blink-dot {
  0%, 90%, 100% { opacity: 1; }
  95% { opacity: 0.3; }
}
</style>
