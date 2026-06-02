<script setup>
import Banner from "../../../components/Banner.vue";
import { preloaderVisible } from "../../../composables/usePreloader";
</script>

<template>
  <div class="hero">
    <div class="hero-content grid">
      <div class="hero-content-inner" id="hero-content-inner">
        <div class="hero-content-copys">
          <p class="hero-kicker">Yuketang AutoPilot</p>
          <h1 class="hero-title">FUCK<br />YU课堂</h1>
          <Banner class="hero-banner" copy="草飞雨课堂" v-if="!preloaderVisible" animated />
          <div class="hero-tags" aria-label="dashboard summary">
            <span class="hero-tag hero-tag--sage">课程</span>
            <span class="hero-tag hero-tag--honey">进度</span>
            <span class="hero-tag hero-tag--clay">队列</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.hero {
  max-height: calc(var(--lvh) * 100);
  height: calc(var(--lvh) * 100);
  width: 100%;
  display: flex;
  position: relative;
  overflow: hidden;

  &-content {
    align-items: center;
    justify-content: center;
    height: 46%;

    @include mixins.landscape {
      height: 100%;

      @include mixins.mq("md") {
        padding-bottom: 30%;
      }

      @include mixins.mq("lg") {
        padding-bottom: 5%;
      }
    }

    &-inner {
      transform-origin: center center;
      grid-column: 1 / 13;
      gap: var(--space-xxl);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      width: fit-content;
      position: relative;
      left: 50%;
      transform: translateX(-50%);

      @include mixins.landscape {
        left: 0;
        transform: translateX(0);
        grid-column: 2 / 13;
        width: fit-content;
      }
    }

    &-copys {
      display: flex;
      flex-direction: column;
      gap: var(--space-xs);
      position: relative;

      @include mixins.mq("md") {
        gap: var(--space-sm);
      }
    }

    &-button {
      width: fit-content;
    }
  }

  &-title {
    font-weight: 900;
    letter-spacing: 0;
    font-size: var(--font-size-title-lg);
    line-height: 0.92;

    @include mixins.landscape {
      font-size: var(--font-size-title-lg);
    }

    @include mixins.landscape-large {
      @include mixins.mq("sm") {
        font-size: var(--font-size-title-xl);
      }

      @include mixins.mq("xl") {
        font-size: var(--font-size-title-xxl);
      }
    }
  }

  &-kicker {
    width: fit-content;
    padding: 6px 12px;
    border: 1px solid rgba(45, 42, 36, 0.12);
    border-radius: 999px;
    background: rgba(255, 252, 246, 0.72);
    color: var(--color-text-300);
    box-shadow: 0 10px 24px rgba(45, 42, 36, 0.08);
    font-family: "ProFontWindows";
    font-size: var(--font-size-xs);
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }

  &-tags {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: 2px;
  }

  &-tag {
    display: inline-flex;
    align-items: center;
    height: 30px;
    padding: 0 12px;
    border-radius: 999px;
    border: 1px solid rgba(45, 42, 36, 0.1);
    color: var(--color-text-400);
    font-size: var(--font-size-xs);
    font-weight: 800;
    box-shadow:
      0 8px 18px rgba(45, 42, 36, 0.1),
      inset 0 1px 0 rgba(255, 255, 255, 0.64);

    &--sage {
      background: #dce9cf;
    }

    &--honey {
      background: #f4dfa8;
    }

    &--clay {
      background: #f1c6b2;
    }
  }

  &-banner {
    position: relative;
    align-self: flex-end;
    z-index: 10;
    margin-top: calc(var(--space-xs) * -1);
    transform: rotate(-5deg);

    @include mixins.mq("sm") {
      transform: rotate(-5deg);
    }

    @include mixins.mq("lg") {
      transform: rotate(-5deg);
    }
  }
}
</style>
