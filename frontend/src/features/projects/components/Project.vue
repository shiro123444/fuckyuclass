<script setup lang="ts">
import { computed, ref, watch } from "vue";

import Footer from "../../../components/Footer.vue";
import { locale } from "../../../i18n/store";
import { projectIds, projectModules } from "../../../content/projects";
import { projectId, projectVisible, recentProjectId } from "../../../composables/useRouteObserver";
import { isTransitioning } from "../../../composables/useProjectTransition";
import { lenis } from "../../../composables/useScroll";
import TaskProject from "./TaskProject.vue";
import ProjectContent from "./ProjectContent.vue";

import type { Locale } from "../../../i18n/types";

const loading = ref(true);
const content = ref(null);
const error = ref<Error | null>(null);

const isTaskProject = computed(() => {
  return !!recentProjectId.value && !projectIds.includes(recentProjectId.value as (typeof projectIds)[number]);
});

const fetchProject = async (project: string | undefined) => {
  if (!project) {
    content.value = null;
    loading.value = false;
    return;
  }

  const modules = projectModules[locale.value as Locale];
  const module = modules[project as keyof typeof modules];

  if (!module) {
    content.value = null;
    error.value = null;
    loading.value = false;
    return;
  }

  try {
    content.value = await module.default;
    loading.value = false;
  } catch (err) {
    error.value = new Error(`Failed to fetch project ${project}`);
    loading.value = false;
  }
};

watch(
  [recentProjectId, locale],
  () => {
    loading.value = true;
    fetchProject(recentProjectId.value || undefined);
  },
  { immediate: true },
);

watch(
  [projectId, isTransitioning, locale],
  () => {
    if (!projectId.value || isTransitioning.value) return;
    lenis.value?.scrollTo(0, { immediate: true });
  },
  { immediate: true },
);
</script>

<template>
  <div
    ref="projectRef"
    :class="[
      'project',
      recentProjectId !== null && `project-${recentProjectId}`,
      isTransitioning && `project-transitioning`,
      projectVisible && `project-visible`,
    ]"
  >
    <div :class="['project-content-wrapper', projectVisible && `project-content-wrapper-visible`]">
      <TaskProject v-if="isTaskProject && recentProjectId && projectVisible" :key="recentProjectId" :task-id="recentProjectId" />
      <ProjectContent v-else-if="content && recentProjectId && projectVisible" :content="content" :projectId="recentProjectId" />
      <Footer v-if="!isTaskProject" :class="['project-footer', `project-${recentProjectId}`]"></Footer>
    </div>
  </div>
</template>

<style scoped lang="scss">
.project {
  min-height: calc(var(--lvh) * 100);
  background-color: var(--color-background-300);
  max-width: calc(var(--lvw) * 100);
  overflow: hidden;

  &-content-wrapper {
    display: flex;
    flex-direction: column;
    justify-content: space-around;
    width: 100%;
    opacity: 0;
    transition: opacity 0.4s ease-out;

    &-visible {
      opacity: 1;
    }
  }

  &-footer {
    position: relative;
    margin-top: auto;
    color: var(--color-text-400);
  }

  ::selection {
    background: var(--color-accent-400);
    color: var(--color-accent-text-400);
    text-shadow: none;
  }

  ::-moz-selection {
    background: var(--color-accent-400);
    color: var(--color-accent-text-400);
    text-shadow: none;
  }
}
</style>
