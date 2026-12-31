<template>
  <div class="object-title" :style="{ fontSize: `${settings.textSize}px` }">
    <div
      v-for="item in data"
      :key="item.objectId"
      class="item"
      :style="{
        transform: `translate(${item.x}px, ${item.y}px)`,
        zIndex: item.zindex ?? 0,
      }"
    >
      <div class="item-class-title" :style="{ background: item.color, color: textOn(item.color) }">
        {{ item.text }}
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
  import { textOn } from '../../../../../../shared/colors';
  import { settings } from '../../../../../../shared/settings';
  import { ITextItem } from './type';

  defineProps<{ data: ITextItem[] }>();
</script>

<style lang="less" scoped></style>
