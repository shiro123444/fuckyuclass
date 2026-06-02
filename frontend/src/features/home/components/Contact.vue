<script setup lang="ts">
import { ref, onMounted, onUnmounted } from "vue";
import { transitions } from "../../../animations";
import type { Task } from "../../../types/task";
import type { DashboardSummary } from "../../../types/dashboard";
import Link from "../../../components/Link.vue";

const contactElement = ref<HTMLElement | null>(null);

const props = defineProps<{
  summary: DashboardSummary;
  connected: boolean;
  activeTask: Task | null;
}>();

const emit = defineEmits<{
  (e: "open-desktop"): void;
}>();

onMounted(() => {
  if (contactElement.value) {
    transitions.contact.setup(contactElement.value);
  }
});

onUnmounted(() => {
  transitions.contact.destroy();
});
</script>

<template>
  <div class="contact grid" ref="contactElement">
    <div class="contact-content">
      <h2 class="contact-title">保持队列运转。</h2>
      <p class="contact-copy">
        {{ props.activeTask ? `当前焦点：${props.activeTask.progress.current_title || props.activeTask.course_url}` : "当前没有运行中的任务，准备接受新的课程投递。" }}
      </p>
      <div class="contact-actions">
        <button class="contact-action contact-action-primary" type="button" @click="emit('open-desktop')">
          投递新课程
        </button>
        <Link
          v-if="props.activeTask"
          class="contact-action contact-action-secondary"
          :to="`/task/${props.activeTask.id}`"
          data-cursor="arrow"
          data-sound="click"
        >
          查看当前任务
        </Link>
        <a v-else class="contact-action contact-action-secondary" href="#projects">
          查看队列
        </a>
      </div>
      <div class="contact-status">
        <span>{{ props.connected ? "实时连接在线" : "等待重连" }}</span>
        <span>运行 {{ props.summary.runningTasks }}</span>
        <span>待刷 {{ props.summary.pendingVideos }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.contact {
  width: 100%;
  max-width: calc(var(--svw) * 100);
  overflow: hidden;
  min-height: calc(var(--lvh) * 100);
  padding: var(--space-outer);
  padding-top: var(--space-lg);

  @include mixins.mq("md") {
    padding-top: 120px;
  }

  &-content {
    position: relative;
    padding-top: var(--space-md);
    grid-column: 1 / 13;
    display: flex;
    flex-direction: column;
    gap: var(--space-md);

    @include mixins.mq("sm") {
      grid-column: 1 / 10;
    }

    @include mixins.mq("md") {
      gap: var(--space-xl);
      grid-column: 2 / 10;
      padding-top: var(--space-lg);
    }

    @include mixins.mq("lg") {
      grid-column: 2 / 8;
    }
  }

  &-title {
    font-weight: 900;
    letter-spacing: 0.02em;
    font-size: var(--font-size-title-md);

    @include mixins.mq("sm") {
      font-size: var(--font-size-title-lg);
    }

    @include mixins.mq("xl") {
      font-size: var(--font-size-title-xl);
    }
  }

  &-copy {
    color: var(--color-text-300);
    font-size: var(--font-size-lg);
    line-height: 1.55;
    max-width: 760px;
  }

  &-actions {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-sm);
    align-items: center;
  }

  &-action {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-height: 44px;
    padding: 0 18px;
    border-radius: 999px;
    border: 1px solid rgba(45, 42, 36, 0.12);
    font-family: inherit;
    font-size: var(--font-size-sm);
    font-weight: 900;
    letter-spacing: 0;
    text-decoration: none;
    cursor: pointer;
    transition: transform 0.18s ease, box-shadow 0.18s ease, background 0.18s ease;

    &:hover {
      transform: translateY(-2px);
      box-shadow: 0 12px 24px rgba(45, 42, 36, 0.14);
    }

    &-primary {
      background: #2d2a24;
      color: #fffaf0;
    }

    &-secondary {
      background: rgba(255, 252, 246, 0.72);
      color: var(--color-text-400);
    }
  }

  &-status {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    color: var(--color-text-300);
    font-size: var(--font-size-sm);

    span {
      padding: 7px 11px;
      border-radius: 999px;
      background: rgba(255, 252, 246, 0.62);
      border: 1px solid rgba(45, 42, 36, 0.08);
    }
  }
}
</style>
