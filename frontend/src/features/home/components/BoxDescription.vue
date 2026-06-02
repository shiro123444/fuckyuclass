<script setup lang="ts">
import { computed, ref, watchEffect, onBeforeUnmount } from "vue";
import gsap from "gsap";
import { BREAKPOINTS } from "../../../utils/sizes";
import { Vector3 } from "three";
import ProjectedElement from "../../../components/ProjectedElement.vue";
import AppearingText from "../../../components/AppearingText.vue";
import { camera } from "../../../three/core/camera";
import type { Task } from "../../../types/task";
import type { DashboardSummary } from "../../../types/dashboard";

const point = new Vector3(-0.9, 2, 6.75);

const wrapperRef = ref<HTMLDivElement | null>(null);
const timelines = ref<{ timeline: gsap.core.Timeline; delay: number }[]>([]);
let matchMedia: gsap.MatchMedia | null = null;

const props = defineProps<{
  summary: DashboardSummary;
  connected: boolean;
  activeTask: Task | null;
}>();

const overallPercent = computed(() => Math.round(props.summary.overallPercent));

const currentTitle = computed(() => {
  if (!props.activeTask) return "待命中";
  return props.activeTask.progress.current_title || "扫描中...";
});

const completedCount = computed(() => props.summary.finishedVideos);
const totalCount = computed(() => props.summary.totalVideos);

const emit = defineEmits<{
  "timeline:created": [timeline: gsap.core.Timeline];
}>();

const handlePanelClick = () => {
  camera.zoomToPanel(point);
};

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
          { clipPath: "inset(0% 0% 0% 100%)" },
          { clipPath: "inset(0% 0% 0% 0%)", duration: 0.3, ease: "none" },
          0,
        );
      } else {
        gsap.set(wrapperEl, { clipPath: "inset(0% 0% 0% 0%)" });
      }

      for (const item of timelines.value) {
        tl.add(() => {
          item.timeline.restart(true);
        }, item.delay + 0.15);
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
</script>

<template>
  <ProjectedElement :point="point">
    <div ref="wrapperRef" class="panel-progress" @click="handlePanelClick" data-cursor="arrow">
      <div class="panel-progress-content">
        <div class="panel-progress-header">
          <span class="panel-progress-header-indicator"></span>
          <AppearingText
            text="刷课进度"
            :steps="1"
            :duration="0.35"
            @timeline:created="(tl: gsap.core.Timeline) => handleTimelineCreated(tl, 0)"
          />
        </div>

        <div class="panel-progress-arc">
          <svg viewBox="0 0 100 100" class="panel-progress-arc-svg">
            <circle
              cx="50" cy="50" r="40"
              class="panel-progress-arc-track"
            />
            <circle
              cx="50" cy="50" r="40"
              class="panel-progress-arc-fill"
              :style="{
                strokeDasharray: `${overallPercent * 2.51} 251`,
              }"
            />
          </svg>
          <div class="panel-progress-arc-value">
            <span class="panel-progress-arc-value-num">{{ overallPercent }}</span>
            <span class="panel-progress-arc-value-unit">%</span>
          </div>
        </div>

        <div class="panel-progress-meta">
          <div class="panel-progress-meta-row">
            <span class="panel-progress-meta-label">当前</span>
            <span class="panel-progress-meta-value panel-progress-meta-value--title">{{ currentTitle }}</span>
          </div>
          <div class="panel-progress-meta-row">
            <span class="panel-progress-meta-label">视频</span>
            <span class="panel-progress-meta-value">{{ completedCount }} / {{ totalCount }}</span>
          </div>
        </div>

        <div class="panel-progress-bar">
          <div class="panel-progress-bar-track">
            <div
              class="panel-progress-bar-fill"
              :style="{ width: `${Math.max(0, Math.min(100, overallPercent))}%` }"
            ></div>
          </div>
        </div>

        <div class="panel-scanline"></div>
      </div>
    </div>
  </ProjectedElement>
</template>

<style scoped lang="scss">
.panel-progress {
  --line-length: min(48px, calc(var(--svw) * 5));

  gap: var(--space-xxs);
  position: absolute;
  bottom: var(--count-height);
  width: calc(100% - var(--space-outer) * 2);
  left: var(--space-outer);
  pointer-events: auto;

  @include mixins.landscape {
    position: relative;
    left: 0;
    bottom: 0;
    width: 480px;
    max-width: calc(var(--svw) * 38);
    transform: translate(-100%, -50%);
    padding-top: 3px;
    padding-right: var(--line-length);
  }

  @include mixins.landscape-large {
    width: 410px;
    max-width: calc(var(--svw) * 32);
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
    background-color: #d69a3a;
    border-radius: 50%;
    box-shadow: 0 0 0 6px rgba(214, 154, 58, 0.12);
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
    border-top: var(--stroke-sm) solid rgba(214, 154, 58, 0.36);
  }

  &-content {
    border: 1px solid rgba(45, 42, 36, 0.12);
    border-radius: var(--radius-lg);
    background:
      linear-gradient(180deg, rgba(255, 252, 246, 0.9), rgba(244, 235, 221, 0.82)),
      radial-gradient(circle at 18% 0%, rgba(244, 223, 168, 0.72), transparent 38%);
    color: var(--color-text-400);
    box-shadow:
      0 16px 36px rgba(45, 42, 36, 0.12),
      inset 0 1px 0 rgba(255, 255, 255, 0.76);
    padding: var(--space-sm) var(--space-md);
    display: flex;
    flex-direction: column;
    gap: var(--space-sm);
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
      border-color: rgba(214, 154, 58, 0.36);
      box-shadow:
        0 20px 42px rgba(45, 42, 36, 0.15),
        inset 0 1px 0 rgba(255, 255, 255, 0.78);
      cursor: pointer;
    }
  }

  &-header {
    display: flex;
    align-items: center;
    gap: var(--space-xs);
    font-size: var(--font-size-sm);
    font-weight: 700;
    letter-spacing: 0;

    &-indicator {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background-color: #d69a3a;
      box-shadow: 0 0 0 5px rgba(214, 154, 58, 0.12);
      animation: pulse-dot 2.2s ease-in-out infinite;
    }
  }

  &-arc {
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    width: 80px;
    height: 80px;
    margin: 0 auto;

    @include mixins.landscape {
      width: 64px;
      height: 64px;
    }

    @include mixins.landscape-large {
      width: 80px;
      height: 80px;
    }

    &-svg {
      width: 100%;
      height: 100%;
      transform: rotate(-90deg);
    }

    &-track {
      fill: none;
      stroke: rgba(45, 42, 36, 0.1);
      stroke-width: 4;
    }

    &-fill {
      fill: none;
      stroke: #d69a3a;
      stroke-width: 4;
      stroke-linecap: round;
      transition: stroke-dasharray 0.5s ease;
      filter: drop-shadow(0 3px 8px rgba(214, 154, 58, 0.28));
    }

    &-value {
      position: absolute;
      display: flex;
      align-items: baseline;
      gap: 1px;

      &-num {
        font-size: var(--font-size-title-sm);
        font-weight: 700;
        font-family: "ProFontWindows", monospace;
      }

      &-unit {
        font-size: var(--font-size-sm);
        opacity: 0.7;
      }
    }
  }
  &-meta {
    display: flex;
    flex-direction: column;
    gap: var(--space-xxs);

    &-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-sm);
    }

    &-label {
      font-size: var(--font-size-xs);
      letter-spacing: 0.08em;
      opacity: 0.6;
      flex-shrink: 0;
    }

    &-value {
      font-size: var(--font-size-sm);
      font-family: "ProFontWindows", monospace;
      text-align: right;

      &--title {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        max-width: 180px;
      }
    }
  }

  &-bar {
    &-track {
      width: 100%;
      height: 3px;
      border-radius: 2px;
      background-color: rgba(45, 42, 36, 0.08);
      overflow: hidden;
    }

    &-fill {
      height: 100%;
      border-radius: 2px;
      background: linear-gradient(90deg, #d69a3a, #f4dfa8);
      box-shadow: 0 6px 14px rgba(214, 154, 58, 0.18);
      transition: width 0.5s ease;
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
</style>
