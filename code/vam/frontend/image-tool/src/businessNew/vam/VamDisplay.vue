<template>
  <div class="vam-display">
    <h4>Image</h4>
    <label v-for="[key, name] in LIGHT" :key="key">{{ name }}<span>{{ config[key] }}</span><input type="range" min="-100" max="100" :data-set="key" v-model.number="config[key]" /></label>
    <label class="check"><input type="checkbox" data-set="imageSmoothing" v-model="config.imageSmoothing" />Smooth image</label>
    <h4>{{ mask ? 'Masks' : 'Objects' }}</h4>
    <label>Color by<select data-set="colorByObject" :value="config.colorByObject ? 'object' : 'class'" @change="config.colorByObject = ($event.target as HTMLSelectElement).value === 'object'"><option value="class">Class</option><option value="object">Object</option></select></label>
    <label v-if="mask">Opacity<span>{{ Math.round(config.maskOpacity * 100) }}%</span><input type="range" min="0.1" max="0.9" step="0.05" data-set="maskOpacity" v-model.number="config.maskOpacity" /></label>
    <template v-else>
      <label>Line width<span>{{ config.strokeWidth }} px</span><input type="range" min="1" max="5" data-set="strokeWidth" v-model.number="config.strokeWidth" /></label>
      <label>Fill of the selected object<span>{{ Math.round(config.baseFillOpacity * 100) }}%</span><input type="range" min="0" max="0.8" step="0.05" data-set="baseFillOpacity" v-model.number="config.baseFillOpacity" /></label>
    </template>
    <label class="check"><input type="checkbox" data-set="showClassTitle" v-model="config.showClassTitle" />Names on the image</label>
    <label v-if="!mask" class="check"><input type="checkbox" data-set="showSizeTips" v-model="config.showSizeTips" />Size while drawing</label>
    <label class="check"><input type="checkbox" data-set="showLine" v-model="config.helperLine.showLine" />Guide lines at the pointer</label>
    <label v-if="!mask" class="check"><input type="checkbox" data-set="grid" v-model="config.bisectrixLine.enable" />Grid
      <select v-if="config.bisectrixLine.enable" :value="config.bisectrixLine.vertical" aria-label="Grid size" @change="grid(Number(($event.target as HTMLSelectElement).value))">
        <option v-for="n in 9" :key="n" :value="n + 1">{{ n + 1 }} × {{ n + 1 }}</option>
      </select>
    </label>
    <button type="button" @click="resetDisplay(editor)">Back to the usual settings</button>
  </div>
</template>
<script setup lang="ts">
  import { useInjectBSEditor } from '../context';
  import { resetDisplay } from './display';

  defineProps<{ mask: boolean }>();
  const editor = useInjectBSEditor();
  const config = editor.state.config as any;
  const LIGHT = [['brightness', 'Brightness'], ['contrast', 'Contrast']];
  function grid(n: number) {
    Object.assign(config.bisectrixLine, { vertical: n, horizontal: n });
  }
</script>
<style>
  .vam-display { padding-top: 6px; border-top: 1px solid #57575c; }
  .vam-display label { font-size: 13px; }
  .vam-display label > span { float: right; color: #bec1ca; font-variant-numeric: tabular-nums; }
  .vam-options .vam-display input[type='range'] { height: 18px; margin-top: 0; }
  .vam-options .vam-display label.check { margin: 5px 0; }
  .vam-options .vam-display label.check select { width: auto; margin: 0 0 0 auto; padding: 1px 6px; }
  .vam-display > button { width: 100%; margin-top: 4px; padding: 6px 10px; border-color: #57575c; }
</style>
