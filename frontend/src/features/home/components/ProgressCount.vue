<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import gsap from "gsap";

const props = defineProps<{
  percent: number;
  label?: string;
}>();

const animatedValue = ref(props.percent);

watch(
  () => props.percent,
  (value) => {
    gsap.to(animatedValue, {
      value,
      duration: 0.45,
      ease: "power2.out",
    });
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  gsap.killTweensOf(animatedValue);
});

const displayPercent = computed(() => Math.round(animatedValue.value));
const clampedPercent = computed(() => Math.max(0, Math.min(100, displayPercent.value)));

const segments = 20;
const filledSegments = computed(() => Math.round((clampedPercent.value / 100) * segments));
</script>

<template>
  <div class="power-bar">
    <div class="power-bar-header">
      <span class="power-bar-label">刷课能量</span>
      <span class="power-bar-percentage">{{ clampedPercent }}%</span>
    </div>
    <div class="power-bar-track">
      <div
        v-for="i in segments"
        :key="i"
        class="power-bar-segment"
        :class="{ 'power-bar-segment--filled': i <= filledSegments }"
      ></div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.power-bar {
  width: 100%;
  color: var(--color-text-400);
}

.power-bar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-xs);
}

.power-bar-label {
  font-size: var(--font-size-xs);
  font-family: "ProFontWindows", monospace;
  letter-spacing: 0;
  color: rgba(95, 86, 70, 0.72);
}

.power-bar-percentage {
  font-size: var(--font-size-sm);
  font-weight: 700;
  color: var(--color-text-400);
  font-family: "ProFontWindows", monospace;
}

.power-bar-track {
  display: flex;
  gap: 2px;
  width: 100%;
  height: 7px;
}

.power-bar-segment {
  flex: 1;
  height: 100%;
  background-color: rgba(45, 42, 36, 0.08);
  border-radius: 999px;
  transition: background-color 0.3s ease, box-shadow 0.3s ease;

  &--filled {
    background: linear-gradient(90deg, #7c9b65, #d69a3a);
    box-shadow: 0 6px 14px rgba(214, 154, 58, 0.18);
  }
}
</style>
