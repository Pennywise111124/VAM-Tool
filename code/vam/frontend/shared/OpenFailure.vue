<template>
  <section v-if="failure" class="vam-failure" role="alert">
    <h2>This task could not be opened</h2>
    <p>{{ failure.text }}</p>
    <div>
      <a class="vam-act main" href="/#/vam-tasks/mine">Go to My tasks</a>
      <button v-if="failure.again" type="button" class="vam-act" @click="reload">Try again</button>
    </div>
  </section>
</template>
<script setup lang="ts">
/** Takes the place of the editor below the header, because without a task its tools and lists have nothing to show. */
import { failure } from './failure';
const reload = () => location.reload();
</script>
<style>
.vam-failure { position: absolute; inset: 0; z-index: 950; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 24px; background: #1e1f22; color: #fff; font: 15px/1.5 -apple-system, 'Segoe UI', sans-serif; text-align: center; }
.vam-failure h2 { margin: 0 0 6px; color: #fff; font-size: 20px; font-weight: 600; }
.vam-failure p { max-width: 520px; margin: 0 0 20px; color: #bec1ca; }
.vam-failure .vam-act { margin: 0 4px; }
.vam-failure .vam-act.main { background: #57ccef; color: #10222b; font-weight: 600; }
</style>
