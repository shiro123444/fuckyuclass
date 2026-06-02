<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";
import gsap from "gsap";

const STORAGE_KEY = "ykt_onboarding_done";
const visible = ref(false);
const step = ref(0);
const overlayRef = ref<HTMLElement | null>(null);
const cardRef = ref<HTMLElement | null>(null);

type OnboardingStep = {
  label: string;
  title: string;
  description: string;
  tone: "leaf" | "sun" | "clay";
};

const steps: OnboardingStep[] = [
  {
    label: "01",
    title: "把课程放进队列",
    description: "粘贴课程链接，或扫码登录后从课程列表选择目标课程。",
    tone: "leaf",
  },
  {
    label: "02",
    title: "任务会自动推进",
    description: "运行、排队、完成和失败状态都会在主页卡片中实时更新。",
    tone: "sun",
  },
  {
    label: "03",
    title: "每个人只看自己的任务",
    description: "浏览器会保存独立身份标识，任务和登录会话按用户隔离。",
    tone: "clay",
  },
];

const total = steps.length;
const progressPct = computed(() => (step.value / (total - 1)) * 100);
const isLast = computed(() => step.value === total - 1);
const currentStep = computed<OnboardingStep>(() => steps[step.value] ?? steps[0]!);

let timeline: gsap.core.Timeline | null = null;

function animateTransition(dir: 1 | -1, target: number) {
  if (!cardRef.value) {
    step.value = target;
    return;
  }

  timeline?.kill();
  timeline = gsap.timeline();
  timeline.to(cardRef.value, {
    opacity: 0,
    y: -12 * dir,
    scale: 0.98,
    duration: 0.14,
    ease: "power2.in",
    onComplete: () => {
      step.value = target;
    },
  });
  timeline.fromTo(
    cardRef.value,
    { opacity: 0, y: 14 * dir, scale: 0.98 },
    { opacity: 1, y: 0, scale: 1, duration: 0.34, ease: "back.out(1.25)" },
  );
}

function nextStep() {
  if (!isLast.value) {
    animateTransition(1, step.value + 1);
    return;
  }
  dismiss();
}

function prevStep() {
  if (step.value > 0) {
    animateTransition(-1, step.value - 1);
  }
}

function dismiss() {
  localStorage.setItem(STORAGE_KEY, "1");
  if (overlayRef.value) {
    gsap.to(overlayRef.value, {
      opacity: 0,
      duration: 0.24,
      onComplete: () => {
        visible.value = false;
      },
    });
  } else {
    visible.value = false;
  }
}

function onKey(event: KeyboardEvent) {
  if (!visible.value) return;
  if (event.key === "Escape") dismiss();
  if (event.key === "ArrowRight") nextStep();
  if (event.key === "ArrowLeft") prevStep();
}

onMounted(() => {
  if (localStorage.getItem(STORAGE_KEY)) return;
  visible.value = true;
  window.addEventListener("keydown", onKey);
  requestAnimationFrame(() => {
    if (overlayRef.value) {
      gsap.fromTo(overlayRef.value, { opacity: 0 }, { opacity: 1, duration: 0.28 });
    }
    if (cardRef.value) {
      gsap.fromTo(
        cardRef.value,
        { opacity: 0, y: 24, rotateX: 5, scale: 0.96 },
        { opacity: 1, y: 0, rotateX: 0, scale: 1, duration: 0.44, ease: "back.out(1.2)" },
      );
    }
  });
});

onUnmounted(() => {
  window.removeEventListener("keydown", onKey);
  timeline?.kill();
});
</script>

<template>
  <Teleport to="body">
    <div v-if="visible" ref="overlayRef" class="guide-overlay" @click.self="dismiss">
      <div ref="cardRef" class="guide-card" :class="`guide-card--${currentStep.tone}`">
        <div class="guide-visual" aria-hidden="true">
          <div class="guide-shadow"></div>
          <div class="guide-block guide-block--back"></div>
          <div class="guide-block guide-block--middle"></div>
          <div class="guide-block guide-block--front">
            <span class="guide-block-mark"></span>
          </div>
        </div>

        <div class="guide-copy">
          <span class="guide-label">{{ currentStep.label }}</span>
          <h2 class="guide-title">{{ currentStep.title }}</h2>
          <p class="guide-description">{{ currentStep.description }}</p>
        </div>

        <div class="guide-progress" aria-hidden="true">
          <span class="guide-progress-fill" :style="{ width: `${progressPct}%` }"></span>
        </div>

        <div class="guide-actions">
          <button class="guide-button guide-button--quiet" type="button" @click="dismiss">跳过</button>
          <div class="guide-actions-main">
            <button
              v-if="step > 0"
              class="guide-button guide-button--icon"
              type="button"
              aria-label="上一步"
              @click="prevStep"
            >
              ←
            </button>
            <button class="guide-button guide-button--primary" type="button" @click="nextStep">
              {{ isLast ? "开始使用" : "继续" }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.guide-overlay {
  position: fixed;
  inset: 0;
  z-index: 99999;
  display: grid;
  place-items: center;
  padding: clamp(18px, 4vw, 48px);
  background:
    linear-gradient(145deg, rgba(250, 246, 238, 0.94), rgba(232, 221, 206, 0.92)),
    repeating-linear-gradient(135deg, rgba(45, 42, 36, 0.035) 0 1px, transparent 1px 12px);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
}

.guide-card {
  --guide-accent: #7c9b65;
  --guide-accent-dark: #50643e;
  --guide-soft: #dce9cf;
  width: min(420px, 100%);
  min-height: 500px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 20px;
  padding: clamp(22px, 5vw, 32px);
  border: 1px solid rgba(45, 42, 36, 0.11);
  border-radius: 22px;
  background:
    linear-gradient(180deg, rgba(255, 252, 246, 0.96), rgba(245, 238, 228, 0.98));
  box-shadow:
    0 24px 80px rgba(45, 42, 36, 0.18),
    0 2px 0 rgba(255, 255, 255, 0.8) inset,
    0 -10px 24px rgba(45, 42, 36, 0.045) inset;
  transform-style: preserve-3d;
}

.guide-card--sun {
  --guide-accent: #d69a3a;
  --guide-accent-dark: #8f641e;
  --guide-soft: #f3d89e;
}

.guide-card--clay {
  --guide-accent: #cf7c5b;
  --guide-accent-dark: #824633;
  --guide-soft: #edc2aa;
}

.guide-visual {
  position: relative;
  height: 172px;
  display: grid;
  place-items: center;
  transform-style: preserve-3d;
}

.guide-shadow {
  position: absolute;
  width: 190px;
  height: 28px;
  bottom: 12px;
  border-radius: 50%;
  background: rgba(45, 42, 36, 0.13);
  filter: blur(12px);
  transform: rotateX(68deg);
}

.guide-block {
  position: absolute;
  border-radius: 18px;
  border: 1px solid rgba(45, 42, 36, 0.08);
  box-shadow:
    0 18px 26px rgba(45, 42, 36, 0.12),
    0 2px 0 rgba(255, 255, 255, 0.76) inset,
    0 -10px 18px rgba(45, 42, 36, 0.08) inset;
}

.guide-block--back {
  width: 94px;
  height: 72px;
  left: 42px;
  top: 58px;
  background: linear-gradient(145deg, #efe3d2, #d8c5ab);
  transform: rotate(-10deg) translateZ(4px);
}

.guide-block--middle {
  width: 122px;
  height: 88px;
  right: 34px;
  top: 42px;
  background: linear-gradient(145deg, var(--guide-soft), #f8efe0);
  transform: rotate(8deg) translateZ(18px);
}

.guide-block--front {
  width: 128px;
  height: 104px;
  top: 34px;
  background: linear-gradient(145deg, #fffaf0, var(--guide-accent));
  transform: translateZ(34px);
}

.guide-block-mark {
  position: absolute;
  left: 26px;
  right: 26px;
  top: 42px;
  height: 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.72);
  box-shadow:
    0 22px 0 -1px rgba(255, 255, 255, 0.42),
    0 -20px 0 -4px rgba(45, 42, 36, 0.1);
}

.guide-copy {
  display: flex;
  flex-direction: column;
  gap: 10px;
  text-align: center;
}

.guide-label {
  align-self: center;
  min-width: 42px;
  padding: 6px 10px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--guide-accent) 16%, white);
  color: var(--guide-accent-dark);
  font-family: "ProFontWindows", monospace;
  font-size: 12px;
  font-weight: 700;
}

.guide-title {
  margin: 0;
  color: var(--color-text-400);
  font-size: clamp(24px, 7vw, 32px);
  line-height: 1.12;
  font-weight: 900;
  letter-spacing: 0;
}

.guide-description {
  margin: 0 auto;
  max-width: 310px;
  color: var(--color-text-300);
  font-size: 15px;
  line-height: 1.75;
}

.guide-progress {
  height: 8px;
  border-radius: 999px;
  background: rgba(45, 42, 36, 0.08);
  overflow: hidden;
}

.guide-progress-fill {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--guide-accent), color-mix(in srgb, var(--guide-accent) 52%, #fff));
  transition: width 0.35s ease;
}

.guide-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}

.guide-actions-main {
  display: flex;
  gap: 8px;
}

.guide-button {
  min-height: 42px;
  border: 1px solid transparent;
  border-radius: 14px;
  padding: 0 18px;
  color: var(--color-text-400);
  background: transparent;
  font: inherit;
  font-size: 14px;
  font-weight: 800;
  cursor: pointer;
  transition:
    transform 0.18s ease,
    box-shadow 0.18s ease,
    background 0.18s ease,
    border-color 0.18s ease;
}

.guide-button--quiet {
  color: var(--color-text-300);
}

.guide-button--quiet:hover {
  background: rgba(45, 42, 36, 0.055);
}

.guide-button--icon {
  width: 42px;
  padding: 0;
  border-color: rgba(45, 42, 36, 0.12);
  background: rgba(255, 255, 255, 0.62);
}

.guide-button--primary {
  min-width: 118px;
  color: #fffaf2;
  background: var(--guide-accent-dark);
  box-shadow: 0 8px 18px color-mix(in srgb, var(--guide-accent) 28%, transparent);
}

.guide-button:hover {
  transform: translateY(-1px);
}

.guide-button:active {
  transform: translateY(0);
}

@media (max-width: 420px) {
  .guide-card {
    min-height: 470px;
  }

  .guide-actions {
    align-items: stretch;
  }

  .guide-button--quiet {
    padding-left: 10px;
    padding-right: 10px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .guide-card,
  .guide-button,
  .guide-progress-fill {
    transition: none;
  }
}
</style>
