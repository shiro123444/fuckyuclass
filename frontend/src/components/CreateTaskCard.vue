<script setup lang="ts">
import { ref } from "vue";
import Notch from "./Notch.vue";
import ButtonRound from "./ButtonRound.vue";
import ArrowRightLong from "./icons/ArrowRightLong.vue";

const props = defineProps<{
  courseUrl: string;
  cookie: string;
  creating: boolean;
}>();

const emit = defineEmits<{
  (e: "update:courseUrl", value: string): void;
  (e: "update:cookie", value: string): void;
  (e: "submit"): void;
}>();

const focused = ref(false);
</script>

<template>
  <div class="create-card" :class="{ 'create-card--focused': focused }">
    <div class="create-card-shell">
      <div class="create-card-top">
        <div class="create-card-poster">
          <div class="create-card-poster-grid"></div>
          <div class="create-card-poster-content">
            <div class="create-card-poster-head">
              <span class="create-card-label">新任务</span>
              <span class="create-card-hint">NEW SWEEP</span>
            </div>
            <div class="create-card-poster-icon">
              <svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" class="create-card-plus">
                <circle cx="24" cy="24" r="22" stroke="currentColor" stroke-width="2" stroke-dasharray="4 3" opacity="0.5" />
                <path d="M24 14V34M14 24H34" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" />
              </svg>
            </div>
          </div>
        </div>
        <div class="create-card-overlay">
          <div class="create-card-edge">
            <ButtonRound class="create-card-button" variant="accent" renderAs="div">
              <ArrowRightLong class="create-card-button-arrow" />
            </ButtonRound>
          </div>
          <Notch class="create-card-notch create-card-notch-left" />
          <Notch class="create-card-notch create-card-notch-right" />
        </div>
      </div>
      <form class="create-card-form" @submit.prevent="emit('submit')">
        <div class="create-card-field">
          <label class="create-card-field-label">课程链接</label>
          <input
            class="create-card-field-input"
            :value="props.courseUrl"
            @input="emit('update:courseUrl', ($event.target as HTMLInputElement).value)"
            @focus="focused = true"
            @blur="focused = false"
            placeholder="https://www.yuketang.cn/v2/web/..."
            required
          />
        </div>
        <div class="create-card-field">
          <label class="create-card-field-label">Session ID</label>
          <input
            class="create-card-field-input"
            :value="props.cookie"
            @input="emit('update:cookie', ($event.target as HTMLInputElement).value)"
            @focus="focused = true"
            @blur="focused = false"
            placeholder="cookie 中的 sessionid 值"
            required
          />
        </div>
        <button class="create-card-submit" type="submit" :disabled="props.creating">
          {{ props.creating ? "正在部署..." : "发起扫课" }}
        </button>
      </form>
    </div>
  </div>
</template>

<style lang="scss" scoped>
.create-card {
  --hover: 0;
  position: relative;
  display: block;
  color: inherit;
  border-radius: var(--radius-xl);
  z-index: var(--z-index-layout);
  transition: transform 0.2s ease;

  &::after {
    content: "";
    position: absolute;
    top: -8px;
    left: -8px;
    width: calc(100% + 16px);
    height: calc(100% + 16px);
    border-radius: var(--radius-xl);
    background-color: var(--color-grayscale-400);
    opacity: 0;
    transition: opacity 0.15s ease-in-out;
    z-index: -1;
  }

  &--focused::after,
  &:hover::after {
    opacity: 1;
  }

  &--focused,
  &:hover {
    --hover: 1;
  }
}

.create-card-shell {
  display: block;
}

.create-card-top {
  aspect-ratio: 16 / 9;
  position: relative;
}

.create-card-poster {
  height: 100%;
  border-radius: var(--radius-lg);
  overflow: hidden;
  position: relative;
  transform: scale(calc(1 + var(--hover) * 0.02));
  transition: transform 0.15s ease-in-out;

  &::before {
    content: "";
    position: absolute;
    inset: 0;
    background:
      radial-gradient(circle at top left, rgba(255, 255, 255, 0.2), transparent 50%),
      linear-gradient(135deg, var(--color-beige-600) 0%, var(--color-beige-500) 100%);
  }
}

.create-card-poster-grid {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(45, 42, 36, 0.06) 1px, transparent 1px),
    linear-gradient(90deg, rgba(45, 42, 36, 0.06) 1px, transparent 1px);
  background-size: 28px 28px;
  mask-image: linear-gradient(to top, black, transparent);
}

.create-card-poster-content {
  position: absolute;
  inset: 0;
  padding: var(--space-md);
  display: flex;
  justify-content: space-between;
  flex-direction: column;
  color: var(--color-text-400);
}

.create-card-poster-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.create-card-label {
  font-size: var(--font-size-title-xs);
  font-weight: 700;
}

.create-card-hint {
  font-family: "ProFontWindows";
  font-size: var(--font-size-sm);
  letter-spacing: 0.08em;
  color: var(--color-text-300);
}

.create-card-poster-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 1;
}

.create-card-plus {
  width: 56px;
  height: 56px;
  color: var(--color-text-300);
  opacity: 0.6;
  transition: opacity 0.2s ease;

  .create-card:hover &,
  .create-card--focused & {
    opacity: 1;
  }
}

.create-card-overlay {
  @include mixins.hover {
    display: none;
  }
}

.create-card-edge {
  position: absolute;
  right: -1px;
  bottom: -1px;
  background-color: var(--color-beige-400);
  padding-left: 6px;
  padding-top: 6px;
  padding-right: 1px;
  padding-bottom: 1px;
  border-radius: 32px 0 0 0;
}

.create-card-notch {
  position: absolute;
  color: var(--color-beige-400);
  --icon-color: var(--color-beige-400);
  transform: scale(-1) rotate(90deg);
  height: var(--radius-lg);

  &-left {
    bottom: 0;
    right: 50px;
  }

  &-right {
    bottom: 50px;
    right: 0;
  }
}

.create-card-button-arrow {
  width: 100%;
  transform: rotate(calc(var(--hover) * -45deg));
  transition: transform 0.15s ease-in-out;
}

.create-card-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  padding-top: var(--space-sm);
}

.create-card-field {
  display: flex;
  flex-direction: column;
  gap: var(--space-xxs);

  &-label {
    font-size: var(--font-size-sm);
    font-weight: 700;
    color: var(--color-text-400);
    letter-spacing: 0.02em;
  }

  &-input {
    width: 100%;
    border: var(--stroke-sm) solid var(--color-border);
    background: var(--color-bg-card);
    color: var(--color-text-400);
    padding: 10px 12px;
    border-radius: var(--radius-md);
    font-family: "ProFontWindows", monospace;
    font-size: var(--font-size-sm);
    outline: none;
    transition: all 0.2s ease;

    &::placeholder {
      color: var(--color-text-muted);
    }

    &:focus {
      border-color: var(--color-accent);
      box-shadow: 0 0 0 3px var(--color-accent-dim);
    }
  }
}

.create-card-submit {
  border: var(--stroke-sm) solid var(--color-text-400);
  background: var(--color-text-400);
  color: var(--color-white-400);
  font-weight: 700;
  padding: 10px var(--space-md);
  border-radius: var(--radius-md);
  font-size: var(--font-size-md);
  cursor: pointer;
  letter-spacing: 0.02em;
  transition: all 0.2s ease;

  &:hover:not(:disabled) {
    background: var(--color-black-400);
    border-color: var(--color-black-400);
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
}
</style>
