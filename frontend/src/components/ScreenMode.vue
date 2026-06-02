<script setup lang="ts">
import { ref, computed, nextTick, onMounted, onUnmounted } from "vue";
import gsap from "gsap";
import type { LoginSession, Course } from "../types/login";
import { startLogin, getLoginStatus, fetchCourses } from "../api/tasks";

const props = defineProps<{
  courseUrl: string;
  cookie: string;
  creating: boolean;
}>();

const emit = defineEmits<{
  (e: "update:courseUrl", value: string): void;
  (e: "update:cookie", value: string): void;
  (e: "submit"): void;
  (e: "exit"): void;
}>();

const tab = ref<"manual" | "scan" | "courses">("manual");
const domain = ref("www.yuketang.cn");
const session = ref<LoginSession | null>(null);
const courses = ref<Course[]>([]);
const courseSearch = ref("");
const polling = ref(false);
const loadingCourses = ref(false);
const error = ref("");
let pollTimer: ReturnType<typeof setInterval> | null = null;

const filteredCourses = computed(() => {
  const q = courseSearch.value.trim().toLowerCase();
  if (!q) return courses.value;
  return courses.value.filter((c) =>
    [c.name, c.class_name, c.teacher].some((f) => (f || "").toLowerCase().includes(q)),
  );
});

const screenRef = ref<HTMLElement | null>(null);
const bootCardRef = ref<HTMLElement | null>(null);
const contentRef = ref<HTMLElement | null>(null);
const phase = ref<"boot" | "ready">("boot");
const bootProgress = ref(0);
const bootMessage = ref("同步本地会话");
const BOOT_READY_AT_SECONDS = 2.05;

const presets = [
  { label: "通用", value: "www.yuketang.cn" },
  { label: "清华", value: "rain.tsinghua.edu.cn" },
  { label: "北邮", value: "grsbupt.yuketang.cn" },
];

let bootTimeline: gsap.core.Timeline | null = null;

const runBoot = () => {
  bootTimeline?.kill();
  phase.value = "boot";
  bootProgress.value = 0;
  bootMessage.value = "同步本地会话";

  bootTimeline = gsap.timeline();
  if (bootCardRef.value) {
    bootTimeline.fromTo(
      bootCardRef.value,
      { opacity: 0, y: 16, scale: 0.98 },
      { opacity: 1, y: 0, scale: 1, duration: 0.32, ease: "power2.out" },
      0,
    );
  }

  bootTimeline.call(() => { bootMessage.value = "同步本地会话"; }, [], 0.2);
  bootTimeline.call(() => { bootMessage.value = "连接课程入口"; }, [], 0.82);
  bootTimeline.call(() => { bootMessage.value = "准备任务面板"; }, [], 1.42);
  bootTimeline.to(bootProgress, { value: 100, duration: 1.9, ease: "power2.out" }, 0.12);
  bootTimeline.call(() => {
    phase.value = "ready";
    nextTick(() => {
      gsap.fromTo(contentRef.value, { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.42, ease: "power2.out" });
    });
  }, [], BOOT_READY_AT_SECONDS);
};

onMounted(runBoot);
onUnmounted(() => {
  bootTimeline?.kill();
  stopPolling();
});

const handleExit = () => {
  if (!screenRef.value) { emit("exit"); return; }
  gsap.to(screenRef.value, {
    opacity: 0, filter: "brightness(2)", duration: 0.25, ease: "power2.in",
    onComplete: () => emit("exit"),
  });
};

async function handleScanLogin() {
  error.value = "";
  polling.value = true;
  try {
    session.value = await startLogin(domain.value);
    startPolling();
  } catch {
    error.value = "启动登录失败";
    polling.value = false;
  }
}

function startPolling() {
  pollTimer = setInterval(async () => {
    if (!session.value) return;
    try {
      const s = await getLoginStatus(session.value.session_id);
      session.value = s;
      if (s.status === "confirmed" && s.cookie) {
        stopPolling();
        emit("update:cookie", s.cookie);
        await loadCourses();
      } else if (s.status === "expired" || s.status === "failed") {
        stopPolling();
        error.value = s.message || (s.status === "expired" ? "二维码已过期" : "登录失败");
      }
    } catch {
      stopPolling();
      error.value = "轮询失败";
    }
  }, 1500);
}

function stopPolling() {
  polling.value = false;
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
}

async function loadCourses() {
  if (!session.value) return;
  loadingCourses.value = true;
  error.value = "";
  try {
    courses.value = await fetchCourses(session.value.session_id);
    if (courses.value.length > 0) {
      tab.value = "courses";
    } else {
      // 登录成功但没抓到课程：cookie 仍然有效，提示用户手动粘贴 URL
      error.value = "登录成功，但未自动识别到课程。可切到「手动输入」粘贴课程 URL（cookie 已自动填好）。";
      tab.value = "manual";
    }
  } catch {
    error.value = "获取课程列表失败，可手动输入课程 URL（cookie 已填好）";
    tab.value = "manual";
  } finally {
    loadingCourses.value = false;
  }
}

function selectCourse(course: Course) {
  emit("update:courseUrl", course.course_url);
  tab.value = "manual";
}
</script>

<template>
  <div class="screen-mode" ref="screenRef">
    <div class="screen-crt"></div>
    <div class="screen-corner screen-corner--tl"></div>
    <div class="screen-corner screen-corner--tr"></div>
    <div class="screen-corner screen-corner--bl"></div>
    <div class="screen-corner screen-corner--br"></div>

    <div class="screen-bar">
      <span class="screen-bar-title">课程桌面</span>
      <button class="screen-bar-close" @click="handleExit">退出</button>
    </div>

    <div v-if="phase === 'boot'" class="screen-boot">
      <div ref="bootCardRef" class="screen-boot-card">
        <div class="screen-boot-blocks" aria-hidden="true">
          <span class="screen-boot-block screen-boot-block--sage"></span>
          <span class="screen-boot-block screen-boot-block--honey"></span>
          <span class="screen-boot-block screen-boot-block--clay"></span>
        </div>
        <h2 class="screen-boot-title">正在打开课程桌面</h2>
        <p class="screen-boot-message">{{ bootMessage }}</p>
        <div class="screen-boot-track">
          <div class="screen-boot-fill" :style="{ width: `${bootProgress}%` }"></div>
        </div>
      </div>
    </div>

    <div v-if="phase === 'ready'" ref="contentRef" class="screen-content">
      <!-- Tab navigation -->
      <div class="screen-tabs">
        <button :class="['screen-tab', { active: tab === 'manual' }]" @click="tab = 'manual'">手动输入</button>
        <button :class="['screen-tab', { active: tab === 'scan' }]" @click="tab = 'scan'">扫码登录</button>
        <button :class="['screen-tab', { active: tab === 'courses' }]" @click="tab = 'courses'" :disabled="courses.length === 0">
          课程列表{{ courses.length ? ` (${courses.length})` : '' }}
        </button>
      </div>

      <!-- Manual input tab -->
      <div v-if="tab === 'manual'" class="screen-panel">
        <div class="screen-form-header">
          <div class="screen-form-icon">▶</div>
          <div>
            <h2 class="screen-form-title">发起扫课任务</h2>
            <p class="screen-form-subtitle">粘贴课程和凭证后加入队列</p>
          </div>
        </div>
        <form class="screen-form" @submit.prevent="emit('submit')">
          <div class="screen-field">
            <label class="screen-field-label">课程链接</label>
            <input class="screen-field-input" :value="props.courseUrl" @input="emit('update:courseUrl', ($event.target as HTMLInputElement).value)" placeholder="https://www.yuketang.cn/v2/web/..." required />
          </div>
          <div class="screen-field">
            <label class="screen-field-label">登录凭证</label>
            <input class="screen-field-input" :value="props.cookie" @input="emit('update:cookie', ($event.target as HTMLInputElement).value)" placeholder="cookie 中的 sessionid 值" required />
          </div>
          <button class="screen-submit" type="submit" :disabled="props.creating">
            {{ props.creating ? "正在加入队列..." : "加入任务队列" }}
          </button>
        </form>
      </div>

      <!-- Scan login tab -->
      <div v-if="tab === 'scan'" class="screen-panel">
        <div class="screen-form-header">
          <div class="screen-form-icon">◎</div>
          <div>
            <h2 class="screen-form-title">扫码获取凭证</h2>
            <p class="screen-form-subtitle">用微信完成一次授权</p>
          </div>
        </div>

        <div class="screen-domain">
          <label class="screen-field-label">学校入口</label>
          <div class="screen-domain-presets">
            <button v-for="p in presets" :key="p.value" :class="['screen-preset', { active: domain === p.value }]" @click="domain = p.value">{{ p.label }}</button>
          </div>
          <input class="screen-field-input" v-model="domain" placeholder="自定义域名" />
        </div>

        <div v-if="session?.qr_code_url && session.status !== 'confirmed'" class="screen-qr">
          <img :src="session.qr_code_url" alt="QR" class="screen-qr-img" />
          <p class="screen-qr-hint">
            {{ session.message || (session.status === 'scanning' ? '请使用微信扫描' : '正在加载...') }}
          </p>
          <button class="screen-mini-btn" @click="handleScanLogin">↻ 重新获取</button>
        </div>

        <div v-else-if="session?.status === 'confirmed'" class="screen-confirmed">
          <p class="screen-confirmed-mark">✓ 登录成功</p>
          <p class="screen-info">cookie 已自动获取并填入</p>
          <button class="screen-submit" :disabled="loadingCourses" @click="loadCourses">
            {{ loadingCourses ? "正在拉取课程..." : "重新拉取课程" }}
          </button>
        </div>

        <button v-else class="screen-submit" :disabled="polling" @click="handleScanLogin">
          {{ polling ? "等待扫码..." : "生成二维码" }}
        </button>

        <p v-if="loadingCourses" class="screen-info">正在拉取课程列表...</p>
      </div>

      <!-- Course list tab -->
      <div v-if="tab === 'courses'" class="screen-panel">
        <div class="screen-form-header">
          <div class="screen-form-icon">📚</div>
          <div>
            <h2 class="screen-form-title">选择课程</h2>
            <p class="screen-form-subtitle">已找到 {{ courses.length }} 门课程</p>
          </div>
        </div>

        <input
          class="screen-field-input"
          v-model="courseSearch"
          placeholder="搜索课程名 / 班级 / 老师"
        />

        <div class="screen-course-list">
          <div v-for="course in filteredCourses" :key="course.id" class="screen-course-item" @click="selectCourse(course)">
            <div class="screen-course-name">{{ course.name }}</div>
            <div class="screen-course-meta">
              <span v-if="course.teacher" class="screen-course-teacher">{{ course.teacher }}</span>
              <span v-if="course.class_name" class="screen-course-class">{{ course.class_name }}</span>
            </div>
          </div>
          <div v-if="filteredCourses.length === 0" class="screen-info">无匹配课程</div>
        </div>
      </div>

      <p v-if="error" class="screen-error">{{ error }}</p>

      <div class="screen-status">
        <span>桌面在线</span>
        <span>{{ session?.status === 'confirmed' ? '已授权' : '待授权' }}</span>
        <span class="screen-status-blink">●</span>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.screen-mode {
  position: fixed;
  inset: 0;
  z-index: 99999;
  display: flex;
  flex-direction: column;
  background:
    radial-gradient(circle at 18% 14%, rgba(220, 233, 207, 0.8), transparent 28%),
    radial-gradient(circle at 82% 12%, rgba(244, 223, 168, 0.7), transparent 30%),
    linear-gradient(180deg, #fff8ed 0%, #f4eadb 55%, #dfd1bc 100%);
  color: var(--color-text-400);
  font-family: inherit;
  padding: clamp(16px, 3vw, 40px);
  overflow: hidden;
}

.screen-crt {
  display: none;
}

.screen-corner {
  position: absolute;
  width: 24px;
  height: 24px;
  border-color: rgba(124, 155, 101, 0.34);
  border-style: solid;
  z-index: 5;
  &--tl { top: 12px; left: 12px; border-width: 2px 0 0 2px; }
  &--tr { top: 12px; right: 12px; border-width: 2px 2px 0 0; }
  &--bl { bottom: 12px; left: 12px; border-width: 0 0 2px 2px; }
  &--br { bottom: 12px; right: 12px; border-width: 0 2px 2px 0; }
}

.screen-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px 8px 16px;
  border: 1px solid rgba(45, 42, 36, 0.1);
  border-radius: var(--radius-lg);
  background: rgba(255, 252, 246, 0.72);
  box-shadow: 0 12px 28px rgba(45, 42, 36, 0.1);
  margin-bottom: clamp(12px, 2vw, 24px);
  position: relative;
  z-index: 20;
}

.screen-bar-title {
  font-size: clamp(13px, 1.2vw, 15px);
  font-weight: 800;
  color: var(--color-text-400);
  letter-spacing: 0;
}

.screen-bar-close {
  background: #2d2a24;
  border: 1px solid rgba(45, 42, 36, 0.08);
  border-radius: 999px;
  color: #fffaf0;
  padding: 8px 14px;
  font-family: inherit;
  font-size: 13px;
  font-weight: 800;
  cursor: pointer;
  letter-spacing: 0;
  transition: all 0.15s ease;
  &:hover { transform: translateY(-1px); box-shadow: 0 8px 18px rgba(45, 42, 36, 0.16); }
}

.screen-boot {
  flex: 1;
  display: flex;
  position: relative;
  z-index: 20;
  width: min(560px, 100%);
  align-self: center;
  align-items: center;
  justify-content: center;
}

.screen-boot-card {
  width: min(440px, 100%);
  padding: clamp(26px, 4vw, 38px);
  border: 1px solid rgba(45, 42, 36, 0.13);
  border-radius: var(--radius-lg);
  background: rgba(255, 252, 246, 0.94);
  box-shadow:
    0 28px 58px rgba(45, 42, 36, 0.16),
    inset 0 1px 0 rgba(255, 255, 255, 0.76);
}

.screen-boot-blocks {
  display: flex;
  gap: 10px;
  margin-bottom: clamp(18px, 2vw, 24px);
}

.screen-boot-block {
  width: 50px;
  height: 42px;
  border-radius: 12px;
  border: 1px solid rgba(45, 42, 36, 0.08);
  box-shadow:
    0 10px 20px rgba(45, 42, 36, 0.1),
    inset 0 1px 0 rgba(255, 255, 255, 0.68);
  animation: boot-float 1.1s ease-in-out infinite;

  &--sage {
    background: linear-gradient(145deg, #fffaf0, #dce9cf 55%, #7c9b65);
  }

  &--honey {
    background: linear-gradient(145deg, #fffaf0, #f4dfa8 55%, #d69a3a);
    animation-delay: 0.12s;
  }

  &--clay {
    background: linear-gradient(145deg, #fffaf0, #f1c6b2 55%, #cf7c5b);
    animation-delay: 0.24s;
  }
}

.screen-boot-title {
  margin: 0;
  color: var(--color-text-400);
  font-size: clamp(22px, 2.8vw, 30px);
  font-weight: 900;
  letter-spacing: 0;
}

.screen-boot-message {
  margin: 6px 0 0;
  color: var(--color-text-300);
  font-size: clamp(13px, 1.2vw, 15px);
}

.screen-boot-track {
  width: 100%;
  height: 8px;
  margin-top: var(--space-md);
  border-radius: 999px;
  background: rgba(45, 42, 36, 0.08);
  overflow: hidden;
}

.screen-boot-fill {
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #7c9b65, #d69a3a);
  box-shadow: 0 6px 14px rgba(214, 154, 58, 0.2);
}

@keyframes boot-float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-5px); }
}
@keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0; } }

.screen-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: clamp(16px, 2vw, 28px);
  position: relative;
  z-index: 20;
}

.screen-tabs {
  display: flex;
  gap: 4px;
  border: 1px solid rgba(45, 42, 36, 0.1);
  border-radius: 999px;
  overflow: hidden;
  background: rgba(255, 252, 246, 0.7);
  padding: 4px;
}

.screen-tab {
  background: none;
  border: none;
  color: var(--color-text-300);
  font-family: inherit;
  font-size: clamp(11px, 1.1vw, 13px);
  padding: 8px 14px;
  border-radius: 999px;
  cursor: pointer;
  font-weight: 800;
  letter-spacing: 0;
  transition: all 0.15s ease;

  &.active { background: #7c9b65; color: #fffaf0; box-shadow: 0 8px 18px rgba(124, 155, 101, 0.2); }
  &:hover:not(.active):not(:disabled) { color: var(--color-text-400); background: rgba(45, 42, 36, 0.05); }
  &:disabled { opacity: 0.3; cursor: not-allowed; }
}

.screen-panel {
  width: 100%;
  max-width: 480px;
  display: flex;
  flex-direction: column;
  gap: clamp(14px, 2vw, 22px);
  padding: clamp(18px, 3vw, 28px);
  border: 1px solid rgba(45, 42, 36, 0.1);
  border-radius: var(--radius-lg);
  background: rgba(255, 252, 246, 0.78);
  box-shadow:
    0 20px 46px rgba(45, 42, 36, 0.12),
    inset 0 1px 0 rgba(255, 255, 255, 0.72);
}

.screen-form-header { display: flex; align-items: center; gap: clamp(12px, 1.5vw, 20px); }
.screen-form-icon {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid rgba(45, 42, 36, 0.1);
  border-radius: 14px;
  background: linear-gradient(145deg, #fffaf0, #dce9cf 58%, #7c9b65);
  box-shadow: 0 12px 22px rgba(45, 42, 36, 0.12);
  font-size: 20px;
  flex-shrink: 0;
}
.screen-form-title { font-size: clamp(18px, 2.2vw, 26px); font-weight: 900; color: var(--color-text-400); margin: 0; }
.screen-form-subtitle { font-size: clamp(12px, 1.1vw, 14px); color: var(--color-text-300); letter-spacing: 0; margin-top: 2px; }

.screen-form { width: 100%; display: flex; flex-direction: column; gap: clamp(12px, 1.5vw, 18px); }
.screen-field { display: flex; flex-direction: column; gap: 4px; }
.screen-field-label { font-size: clamp(12px, 1.1vw, 13px); color: var(--color-text-300); letter-spacing: 0; font-weight: 800; }

.screen-field-input {
  width: 100%;
  background: rgba(255, 255, 255, 0.66);
  border: 1px solid rgba(45, 42, 36, 0.12);
  border-radius: 14px;
  color: var(--color-text-400);
  padding: clamp(10px, 1.2vw, 14px) clamp(12px, 1.5vw, 16px);
  font-family: inherit;
  font-size: clamp(13px, 1.3vw, 15px);
  outline: none;
  transition: all 0.2s ease;
  &::placeholder { color: rgba(95, 86, 70, 0.45); }
  &:focus { border-color: rgba(124, 155, 101, 0.48); background: rgba(255, 255, 255, 0.86); box-shadow: 0 0 0 4px rgba(124, 155, 101, 0.12); }
}

.screen-submit {
  margin-top: 4px;
  background: #2d2a24;
  border: 1px solid rgba(45, 42, 36, 0.08);
  border-radius: 16px;
  color: #fffaf0;
  padding: clamp(12px, 1.4vw, 16px);
  font-family: inherit;
  font-size: clamp(14px, 1.4vw, 16px);
  font-weight: 900;
  letter-spacing: 0;
  cursor: pointer;
  transition: all 0.2s ease;
  &:hover:not(:disabled) { box-shadow: 0 12px 24px rgba(45, 42, 36, 0.18); transform: translateY(-1px); }
  &:disabled { opacity: 0.4; cursor: not-allowed; }
}

.screen-domain { display: flex; flex-direction: column; gap: 8px; }
.screen-domain-presets { display: flex; gap: 6px; flex-wrap: wrap; }

.screen-preset {
  background: none;
  border: 1px solid rgba(45, 42, 36, 0.12);
  border-radius: 999px;
  color: var(--color-text-300);
  font-family: inherit;
  font-size: 12px;
  padding: 6px 12px;
  cursor: pointer;
  transition: all 0.15s ease;
  &.active { border-color: #7c9b65; color: #fffaf0; background: #7c9b65; }
  &:hover:not(.active) { border-color: rgba(124, 155, 101, 0.45); }
}

.screen-qr { text-align: center; display: flex; flex-direction: column; align-items: center; gap: 8px; }
.screen-qr-img {
  width: 100%;
  max-width: 360px;
  border: 1px solid rgba(45, 42, 36, 0.12);
  border-radius: 16px;
  background: #fff;
  box-shadow: 0 14px 28px rgba(45, 42, 36, 0.12);
}
.screen-qr-hint { font-size: 12px; color: var(--color-text-300); }

.screen-mini-btn {
  background: rgba(255, 255, 255, 0.6);
  border: 1px solid rgba(45, 42, 36, 0.12);
  border-radius: 999px;
  color: var(--color-text-400);
  font-family: inherit;
  font-size: 11px;
  padding: 6px 12px;
  cursor: pointer;
  transition: all 0.15s ease;
  &:hover { background: rgba(124, 155, 101, 0.12); border-color: rgba(124, 155, 101, 0.45); }
}

.screen-confirmed {
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}
.screen-confirmed-mark {
  font-size: clamp(18px, 2.2vw, 24px);
  color: #0f996d;
  font-weight: 900;
  letter-spacing: 0;
}

.screen-course-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-height: 320px;
  overflow-y: auto;
}

.screen-course-item {
  padding: 10px 14px;
  border: 1px solid rgba(45, 42, 36, 0.1);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.5);
  cursor: pointer;
  transition: all 0.15s ease;
  &:hover { border-color: rgba(124, 155, 101, 0.42); background: rgba(255, 255, 255, 0.72); }
}

.screen-course-name { font-size: 14px; color: var(--color-text-400); font-weight: 800; }
.screen-course-meta { display: flex; gap: 10px; margin-top: 3px; flex-wrap: wrap; }
.screen-course-teacher { font-size: 11px; opacity: 0.6; }
.screen-course-class { font-size: 11px; opacity: 0.4; }

.screen-error { color: #c45f51; font-size: 12px; }
.screen-info { color: var(--color-text-300); font-size: 12px; }

.screen-status {
  display: flex;
  gap: clamp(12px, 2vw, 22px);
  font-size: clamp(11px, 1vw, 12px);
  color: var(--color-text-300);
  letter-spacing: 0;
  flex-wrap: wrap;
  justify-content: center;
}
.screen-status-blink { animation: blink 1.2s step-end infinite; color: #7c9b65; }
</style>
