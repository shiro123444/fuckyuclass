<script setup lang="ts">
import { computed, ref, watchEffect, onBeforeUnmount } from "vue";
import gsap from "gsap";
import AppearingText from "../../../components/AppearingText.vue";
import { BREAKPOINTS } from "../../../utils/sizes";
import { Vector3 } from "three";
import type { DashboardSummary } from "../../../types/dashboard";
import type { Task } from "../../../types/task";
import ProjectedElement from "../../../components/ProjectedElement.vue";
import { camera } from "../../../three/core/camera";

const point = new Vector3(-0.76, 3.6, 6.75);

const wrapperRef = ref<HTMLDivElement | null>(null);
const timelines = ref<{ timeline: gsap.core.Timeline; delay: number }[]>([]);
let matchMedia: gsap.MatchMedia | null = null;

const props = defineProps<{
  summary: DashboardSummary;
  connected: boolean;
  activeTask: Task | null;
}>();

const statusItems = computed(() => [
  {
    label: "链路",
    value: props.connected ? "在线" : "轮询中",
    status: props.connected ? "green" : "yellow",
    delay: 0.1,
  },
  {
    label: "任务",
    value: `${props.summary.runningTasks} 个运行中`,
    status: props.summary.runningTasks > 0 ? "green" : "yellow",
    delay: 0.2,
  },
  {
    label: "引擎",
    value: props.summary.failedTasks > 0 ? "异常" : "正常",
    status: props.summary.failedTasks > 0 ? "red" : "green",
    delay: 0.3,
  },
  {
    label: "队列",
    value: `共 ${props.summary.totalTasks} 个`,
    status: "green" as const,
    delay: 0.4,
  },
]);

const emit = defineEmits<{
  (e: "timeline:created", timeline: gsap.core.Timeline): void;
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
      isLandscape: `(min-aspect-ratio: 1)`,
    },
    (context) => {
      const { conditions } = context;
      const { isLandscape } = conditions as { isMobile: boolean; isDesktop: boolean; isLandscape: boolean };

      const tl = gsap.timeline({ paused: true });

      if (isLandscape) {
        tl.fromTo(
          wrapperEl,
          { clipPath: "inset(0% 0% 0% 100%)" },
          { clipPath: "inset(0% 0% 0% 0%)", duration: 0.3, ease: "none" },
          0,
        );
      } else {
        gsap.set(wrapperEl, { clipPath: "inset(0% 0% 0% 0%)" });
      }

      if (isLandscape) {
        for (const item of timelines.value) {
          tl.add(() => {
            item.timeline.restart(true);
          }, item.delay + 0.25);
        }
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
</script>

<template>
  <ProjectedElement :point="point">
    <div ref="wrapperRef" class="panel-status" @click="handlePanelClick" data-cursor="arrow">
      <div class="panel-status-content">
        <div class="panel-status-header">
          <span class="panel-status-header-indicator"></span>
          <AppearingText
            text="系统状态"
            :steps="1"
            :duration="0.35"
            @timeline:created="(tl: gsap.core.Timeline) => handleTimelineCreated(tl, 0)"
          />
        </div>

        <div class="panel-status-items">
          <div
            v-for="item in statusItems"
            :key="item.label"
            class="panel-status-item"
          >
            <span
              class="panel-status-item-dot"
              :class="`panel-status-item-dot--${item.status}`"
            ></span>
            <span class="panel-status-item-label">
              <AppearingText
                :text="`${item.label}: ${item.value}`"
                :steps="2"
                :duration="0.35"
                @timeline:created="(tl: gsap.core.Timeline) => handleTimelineCreated(tl, item.delay)"
              />
            </span>
          </div>
        </div>

        <div class="panel-status-uptime">
          <span class="panel-status-uptime-label">运行中</span>
          <span class="panel-status-uptime-pulse"></span>
        </div>

        <div class="panel-scanline"></div>
      </div>
    </div>
  </ProjectedElement>
</template>

<style scoped lang="scss">
.panel-status {
  --line-length: min(48px, calc(var(--svw) * 5));

  display: none;
  pointer-events: auto;

  @include mixins.landscape {
    display: block;
    position: absolute;
    padding-bottom: 3px;
    padding-right: var(--line-length);
    width: 240px;
    max-width: calc(var(--svw) * 30);
    transform: translate(-100%, -50%);
  }

  @include mixins.landscape-large {
    width: 240px;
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
    right: 0;
    width: 11px;
    height: 11px;
    background-color: #7c9b65;
    border-radius: 50%;
    box-shadow: 0 0 0 6px rgba(124, 155, 101, 0.12);
    animation: pulse-dot 2.8s ease-in-out infinite;
  }

  &::before {
    content: "";
    position: absolute;
    top: 50%;
    transform: translateY(-50%);
    right: 0;
    width: var(--line-length);
    height: 0;
    border-bottom: var(--stroke-sm) solid rgba(124, 155, 101, 0.36);
  }

  &-content {
    border: 1px solid rgba(45, 42, 36, 0.12);
    border-radius: var(--radius-lg);
    background:
      linear-gradient(180deg, rgba(255, 252, 246, 0.9), rgba(244, 235, 221, 0.82)),
      radial-gradient(circle at 16% 0%, rgba(220, 233, 207, 0.7), transparent 36%);
    color: var(--color-text-400);
    box-shadow:
      0 16px 36px rgba(45, 42, 36, 0.12),
      inset 0 1px 0 rgba(255, 255, 255, 0.76);
    display: flex;
    flex-direction: column;
    gap: var(--space-xs);
    padding: var(--space-xs) var(--space-sm);
    position: relative;
    overflow: hidden;
    transition: border-color 0.3s ease, box-shadow 0.3s ease;

    @include mixins.mq("md") {
      padding: var(--space-sm) var(--space-md);
    }

    &:hover {
      border-color: rgba(124, 155, 101, 0.36);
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

    @include mixins.mq("md") {
      font-size: var(--font-size-title-xxs);
    }

    &-indicator {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background-color: #7c9b65;
      box-shadow: 0 0 0 5px rgba(124, 155, 101, 0.12);
      animation: pulse-dot 2.2s ease-in-out infinite;
    }
  }

  &-items {
    display: flex;
    flex-direction: column;
    gap: var(--space-xxs);
  }

  &-item {
    display: flex;
    align-items: center;
    gap: var(--space-xs);
    height: var(--icon-size-sm);

    &-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      flex-shrink: 0;
      animation: blink-dot 2.5s ease-in-out infinite;

      &--green {
        background-color: #7c9b65;
        box-shadow: 0 0 0 4px rgba(124, 155, 101, 0.12);
      }

      &--yellow {
        background-color: #d69a3a;
        box-shadow: 0 0 0 4px rgba(214, 154, 58, 0.12);
        animation-duration: 1.5s;
      }

      &--red {
        background-color: #cf7c5b;
        box-shadow: 0 0 0 4px rgba(207, 124, 91, 0.12);
        animation-duration: 1s;
      }
    }

    &-label {
      font-size: var(--font-size-sm);
      font-family: "ProFontWindows", monospace;
      letter-spacing: 0;
      white-space: nowrap;

      @include mixins.mq("md") {
        font-size: var(--font-size-md);
      }
    }
  }

  &-uptime {
    display: flex;
    align-items: center;
    gap: var(--space-xs);
    padding-top: var(--space-xxs);
    border-top: 1px solid rgba(45, 42, 36, 0.08);

    &-label {
      font-size: var(--font-size-xs);
      letter-spacing: 0.1em;
      opacity: 0.5;
    }

    &-pulse {
      width: 24px;
      height: 8px;
      position: relative;
      overflow: hidden;

      &::after {
        content: "";
        position: absolute;
        top: 50%;
        left: 0;
        width: 100%;
        height: 2px;
        transform: translateY(-50%);
        background: linear-gradient(90deg, transparent, #7c9b65, transparent);
        animation: sweep-pulse 2s linear infinite;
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

@keyframes sweep-pulse {
  0% { transform: translateY(-50%) translateX(-100%); }
  100% { transform: translateY(-50%) translateX(100%); }
}
</style>
