<script setup lang="ts">
import type { TaskStatus } from "../types/task";

const props = defineProps<{ status: TaskStatus }>();

const labels: Record<TaskStatus, string> = {
  pending: "等待中",
  queued: "排队中",
  running: "运行中",
  completed: "已完成",
  failed: "失败",
  cancelled: "已取消",
};
</script>

<template>
  <span class="badge" :class="`badge--${props.status}`">
    <span class="badge-dot"></span>
    {{ labels[props.status] }}
  </span>
</template>

<style lang="scss" scoped>
.badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: var(--font-size-xs);
  font-weight: 600;
  letter-spacing: 0.02em;
}

.badge-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}

.badge--pending {
  background: rgba(208, 122, 28, 0.14);
  color: #d07a1c;

  .badge-dot {
    background: #d07a1c;
  }
}

.badge--queued {
  background: rgba(214, 154, 58, 0.16);
  color: #8f641e;

  .badge-dot {
    background: #d69a3a;
    animation: pulse 1.5s ease-in-out infinite;
  }
}

.badge--running {
  background: rgba(124, 155, 101, 0.16);
  color: #50643e;

  .badge-dot {
    background: #7c9b65;
    animation: pulse 1.5s ease-in-out infinite;
  }
}

.badge--completed {
  background: rgba(15, 153, 109, 0.14);
  color: #0f996d;

  .badge-dot {
    background: #0f996d;
  }
}

.badge--failed {
  background: rgba(196, 95, 81, 0.14);
  color: #c45f51;

  .badge-dot {
    background: #c45f51;
  }
}

.badge--cancelled {
  background: rgba(103, 114, 124, 0.15);
  color: var(--color-gray-500);

  .badge-dot {
    background: var(--color-gray-500);
  }
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.4;
  }
}
</style>
