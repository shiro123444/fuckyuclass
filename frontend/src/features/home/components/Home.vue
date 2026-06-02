<script setup lang="ts">
import Layout from "../../../components/Layout.vue";
import Hero from "./Hero.vue";
import About from "./About.vue";
import Projects from "./Projects.vue";
import Contact from "./Contact.vue";
import { ref, onMounted, onUnmounted, watchEffect, computed, watch } from "vue";
import { three } from "../../../three";
import { camera } from "../../../three/core/camera";

import { animations } from "../../../animations";
import HeaderHome from "../../../components/HeaderHome.vue";
import ScreenMode from "../../../components/ScreenMode.vue";
import { preloaderVisible } from "../../../composables/usePreloader";
import ScrollIcon from "../../../components/ScrollIcon.vue";
import { raycast } from "../../../three/utils/raycast";
import gsap from "gsap";
import { useAgent } from "../../../composables/useAgent";
import { projectId, projectVisible } from "../../../composables/useRouteObserver";
import { isTransitioning } from "../../../composables/useProjectTransition";
import { lenis } from "../../../composables/useScroll";
import { renderer } from "../../../three/core/renderer";
import { fetchTasks, createTask, fetchQueueInfo } from "../../../api/tasks";
import { useWebSocket } from "../../../composables/useWebSocket";

import type { QueueInfo, Task } from "../../../types/task";
import type { DashboardSummary } from "../../../types/dashboard";

const introRef = ref<HTMLElement | null>(null);
const stickyObserver = ref<IntersectionObserver | null>(null);
const scrolledPastIntro = ref(false);
const projectsLoaded = ref(false);
const contactRef = ref<HTMLElement | null>(null);
const contactBottom = ref<number>(0);
const aboutSpacerRef = ref<HTMLElement | null>(null);
const isHoveringObject3D = ref<boolean>(false);
const threeCanvasRef = ref<HTMLCanvasElement | null>(null);
const threeInitialized = ref<boolean>(false);
const tasks = ref<Task[]>([]);
const queueInfo = ref<QueueInfo | null>(null);
const loading = ref(true);
const creating = ref(false);
const courseUrl = ref("");
const cookie = ref("");
const { isTouch } = useAgent();
let pollTimer: ReturnType<typeof setInterval> | null = null;

const { connected, onEvent, disconnect } = useWebSocket("/ws/all");

const sortedTasks = computed(() =>
  [...tasks.value].sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()),
);

const summary = computed<DashboardSummary>(() => {
  let totalVideos = 0;
  let pendingVideos = 0;
  let totalCompleted = 0;

  for (const task of tasks.value) {
    const stats = task.progress.stats;
    const videos = stats.videos || 0;
    const pending = stats.pending || 0;
    const completed = Math.min(videos, (stats.finished || 0) + task.progress.completed_count);
    totalVideos += videos;
    pendingVideos += pending;
    totalCompleted += completed;
  }

  return {
    totalTasks: tasks.value.length,
    runningTasks: tasks.value.filter((task) => task.status === "running").length,
    completedTasks: tasks.value.filter((task) => task.status === "completed").length,
    failedTasks: tasks.value.filter((task) => task.status === "failed").length,
    cancelledTasks: tasks.value.filter((task) => task.status === "cancelled").length,
    totalVideos,
    pendingVideos,
    finishedVideos: totalCompleted,
    totalCompleted,
    overallPercent: totalVideos ? Math.round((totalCompleted / totalVideos) * 100) : 0,
  };
});

const activeTask = computed<Task | null>(
  () => sortedTasks.value.find((task) => task.status === "running") || sortedTasks.value[0] || null,
);

const handleIntersection = (entries: IntersectionObserverEntry[]) => {
  scrolledPastIntro.value = entries[0]?.isIntersecting ?? false;
};

const isStickyVisible = computed(() => {
  return scrolledPastIntro.value || !projectsLoaded.value;
});

const updateContactBottomOffset = () => {
  if (!contactRef.value) return;
  const bounding = contactRef.value.getBoundingClientRect();
  const documentBottom = document.documentElement.scrollHeight;
  const elementBottom = bounding.bottom + window.scrollY;
  contactBottom.value = documentBottom - elementBottom;
};

const upsertTask = (task: Task) => {
  const index = tasks.value.findIndex((item) => item.id === task.id);
  if (index === -1) {
    tasks.value.unshift(task);
  } else {
    tasks.value[index] = task;
    tasks.value = [...tasks.value];
  }
};

const removeTask = (id: string) => {
  tasks.value = tasks.value.filter((task) => task.id !== id);
};

const loadTasks = async () => {
  try {
    tasks.value = await fetchTasks();
  } catch (error) {
    console.error("Failed to load tasks:", error);
  } finally {
    loading.value = false;
  }
};

const loadQueueInfo = async () => {
  try {
    queueInfo.value = await fetchQueueInfo();
  } catch (error) {
    console.error("Failed to load queue info:", error);
  }
};

const loadDashboard = async () => {
  await Promise.all([loadTasks(), loadQueueInfo()]);
};

const handleCreate = async () => {
  if (!courseUrl.value.trim() || !cookie.value.trim() || creating.value) return;

  creating.value = true;
  try {
    const task = await createTask(courseUrl.value.trim(), cookie.value.trim());
    upsertTask(task);
    await loadQueueInfo();
    courseUrl.value = "";
    cookie.value = "";
  } catch (error) {
    console.error("Failed to create task:", error);
  } finally {
    creating.value = false;
  }
};

watch([projectVisible, isTransitioning], () => {
  if (!projectVisible.value) {
    updateContactBottomOffset();
  }
});

watchEffect((onInvalidate) => {
  if (!contactRef.value || preloaderVisible.value) return;

  const resizeObserver = new ResizeObserver(updateContactBottomOffset);
  resizeObserver.observe(contactRef.value as HTMLElement);

  onInvalidate(() => {
    resizeObserver.disconnect();
  });
});

const updateCursor = () => {
  if (isTouch.value) return;
  const hoveringBox = raycast.getHoveringBox();
  const shouldBePointer = !!hoveringBox;

  if (shouldBePointer !== isHoveringObject3D.value) {
    isHoveringObject3D.value = shouldBePointer;
    document.documentElement.style.cursor = shouldBePointer ? "pointer" : "";
  }
};

const handleProjectsLoaded = () => {
  projectsLoaded.value = true;
};

onEvent((event) => {
  if (event.type === "init") {
    tasks.value = (event.data?.tasks || []) as Task[];
    loading.value = false;
    return;
  }

  if (event.type === "task_created" || event.type === "task_updated") {
    upsertTask(event.data as Task);
    loadQueueInfo();
    return;
  }

  if (event.type === "task_deleted") {
    removeTask(event.data.id as string);
    loadQueueInfo();
  }
});

const isScreenFocused = ref(false);

const handleOpenScreen = () => {
  isScreenFocused.value = true;
};

const handleExitScreen = () => {
  camera.zoomOut();
};

// Lock scroll when ScreenMode overlay is open (Lenis bypasses CSS overflow: hidden)
watch(isScreenFocused, (focused) => {
  if (focused) {
    lenis.value?.stop();
    document.body.style.overflow = "hidden";
  } else {
    lenis.value?.start();
    document.body.style.overflow = "";
  }
});

const handleKeyDown = (e: KeyboardEvent) => {
  if (e.key === "Escape") {
    if (isScreenFocused.value) {
      handleExitScreen();
    } else if (camera.panelFocus.active) {
      camera.zoomOutPanel();
    }
  }
};


onMounted(() => {
  stickyObserver.value = new IntersectionObserver(handleIntersection);
  stickyObserver.value.observe(introRef.value as HTMLElement);

  if (threeCanvasRef.value && !threeInitialized.value) {
    three.init(threeCanvasRef.value);
    threeInitialized.value = true;
  }

  loadDashboard();
  gsap.ticker.add(updateCursor);

  camera.focusState.onFocusChange = (focused: boolean) => {
    isScreenFocused.value = focused;
  };
  window.addEventListener("keydown", handleKeyDown);

  pollTimer = setInterval(() => {
    if (!connected.value) {
      loadDashboard();
    }
  }, 5000);
});

onUnmounted(() => {
  stickyObserver.value?.disconnect();
  stickyObserver.value = null;

  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }

  disconnect();
  three.destroy();
  document.documentElement.style.cursor = "";
  document.body.style.overflow = "";
  gsap.ticker.remove(updateCursor);
  animations.destroy();

  if (camera.focusState.onFocusChange) {
    camera.focusState.onFocusChange = null;
  }
  window.removeEventListener("keydown", handleKeyDown);
});

watchEffect((onInvalidate) => {
  if (projectsLoaded.value && threeInitialized.value && !preloaderVisible.value) {
    animations.init();
    three.updateTasks(tasks.value);
  }

  onInvalidate(() => {
    animations.destroy();
  });
});

watch(
  projectVisible,
  (newVal) => {
    renderer.setIsActive(!newVal);
  },
  { immediate: true },
);

watch(
  tasks,
  (newTasks) => {
    three.updateTasks(newTasks);
  },
  { deep: true },
);
</script>

<template>
  <!-- Full-screen ScreenMode overlay: hides everything else -->
  <ScreenMode
    v-if="isScreenFocused"
    :course-url="courseUrl"
    :cookie="cookie"
    :creating="creating"
    @update:course-url="courseUrl = $event"
    @update:cookie="cookie = $event"
    @submit="handleCreate"
    @exit="handleExitScreen"
  />

  <!-- Keep the canvas mounted while ScreenMode is active so Three.js keeps its renderer target. -->
  <div
    v-show="!isScreenFocused"
    :class="[
      'home-wrapper',
      typeof projectId === 'string' && isTransitioning && `home-wrapper-out`,
      typeof projectId !== 'string' && isTransitioning && `home-wrapper-in`,
    ]"
  >
    <ScrollIcon />
    <Layout>
      <div class="intro-wrapper" ref="introRef">
        <div
          class="intro-sticky"
          :class="{ 'intro-sticky-visible': isStickyVisible }"
          :style="{ '--contact-bottom': `${contactBottom}px` }"
        >
          <canvas :class="['three-canvas', { 'three-canvas-contact': !isStickyVisible }]" ref="threeCanvasRef"></canvas>

          <div :class="{ 'intro-about-hidden': !isStickyVisible }">
            <About
              :spacer-ref="aboutSpacerRef"
              :summary="summary"
              :connected="connected"
              :active-task="activeTask"
            />
          </div>
        </div>
        <Hero
          class="intro-hero"
          id="hero"
        />
        <div class="intro-wrapper-spacer"></div>
        <div class="about-spacer" ref="aboutSpacerRef" id="about"></div>
      </div>
      <Projects
        id="projects"
        :tasks="sortedTasks"
        :queue-info="queueInfo"
        :loading="loading"
        @loaded="handleProjectsLoaded"
      />
      <div ref="contactRef" class="home-contact">
        <Contact
          id="contact"
          v-if="projectsLoaded"
          :summary="summary"
          :connected="connected"
          :active-task="activeTask"
          @open-desktop="handleOpenScreen"
        />
      </div>
      <footer class="home-footer">
        <div class="home-footer-copy">由 Nexus 驱动</div>
      </footer>
    </Layout>
  </div>
  <HeaderHome v-if="projectsLoaded && !isScreenFocused" />
</template>

<style scoped lang="scss">
.three-canvas {
  width: calc(var(--svw) * 100);
  height: calc(var(--lvh) * 100);
  max-height: calc(var(--lvh) * 100);
  position: relative;
  overflow: hidden;

  &-contact {
    position: absolute;
    bottom: var(--contact-bottom);
    left: 0;
    width: 100%;
    height: calc(var(--lvh) * 100);
    max-height: calc(var(--lvh) * 100);
  }
}

.home {
  &-wrapper {
    transform-origin: center center;

    &-out {
      animation: home-wrapper-out var(--transition-route-duration) var(--transition-route-ease);
    }

    &-in {
      animation: home-wrapper-in var(--transition-route-duration) var(--transition-route-ease);
    }

    @keyframes home-wrapper-out {
      0% {
        transform: scale(1);
      }
      100% {
        transform: scale(0.95);
      }
    }

    @keyframes home-wrapper-in {
      0% {
        transform: scale(0.95);
      }
      100% {
        transform: scale(1);
      }
    }
  }

  &-contact {
    width: 100%;
    min-height: calc(var(--lvh) * 100);
    max-height: calc(var(--lvh) * 100);
  }

  &-footer {
    width: 100%;
    padding: var(--space-xxl) var(--space-outer);
    display: flex;
    flex-direction: column;
    gap: var(--space-xs);
    text-align: center;
    color: var(--color-text-300);
    font-size: var(--font-size-sm);
  }
}

.about-spacer {
  max-height: calc(var(--lvh) * 250);
  min-height: calc(var(--lvh) * 250);
  pointer-events: none;
}

.intro-wrapper {
  width: 100%;
  display: flex;
  flex-direction: column;
  pointer-events: none;

  &-spacer {
    display: none;

    @include mixins.mq("md") {
      display: block;
      height: 200px;
    }
  }
}

.intro-hero {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  max-height: calc(var(--lvh) * 100);
  min-height: calc(var(--lvh) * 100);
  overflow: hidden;
}

.intro-about-hidden {
  visibility: hidden;
}

.intro-sticky {
  top: 0;
  left: 0;
  width: 100%;
  max-height: calc(var(--lvh) * 100);
  min-height: calc(var(--lvh) * 100);
  overflow: hidden;
  z-index: -1;
  display: flex;
  align-items: flex-end;
  pointer-events: auto;

  &-visible {
    position: sticky;
  }
}

/* Screen Form Overlay Styles removed - now handled by ScreenMode component */
</style>
