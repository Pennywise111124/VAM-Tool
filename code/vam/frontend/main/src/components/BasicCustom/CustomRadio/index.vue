<template>
  <div :class="`${prefixCls}`">
    <div class="options" role="radiogroup">
      <div
        role="radio"
        tabindex="0"
        :aria-checked="type === null"
        :class="`item ${type === null ? 'active' : null}`"
        @keydown.enter.prevent="handleChange(null)"
        @keydown.space.prevent="handleChange(null)"
        @click="
          () => {
            handleChange(null);
          }
        "
      >
        All
      </div>
      <div
        v-for="item in options"
        :key="item.label"
        role="radio"
        tabindex="0"
        :aria-checked="item.value === type"
        :class="`item ${item.value === type ? 'active' : null}`"
        @keydown.enter.prevent="handleChange(item.value)"
        @keydown.space.prevent="handleChange(item.value)"
        @click="
          () => {
            handleChange(item.value);
          }
        "
      >
        {{ item.label }}
      </div>
    </div>
  </div>
</template>
<script lang="ts" setup>
  import { defineProps, defineEmits } from 'vue';
  import { useDesign } from '/@/hooks/web/useDesign';
  // const active = ref<string>();
  const { prefixCls } = useDesign('custom-radio');

  // const { t } = useI18n();
  defineProps<{
    options: { label: string; value: string }[];
    type: Nullable<string>;
  }>();
  const emits = defineEmits(['update:type']);

  const handleChange = (value) => {
    emits('update:type', value);
    // active.value = value;
  };
</script>
<style lang="less" scoped>
  @prefix-cls: ~'@{namespace}-custom-radio';
  .@{prefix-cls} {
    color: #333;
    // display: flex;
    margin-top: 6px;
    font-size: 12px;
    .options {
      .item {
        display: inline-flex;
        cursor: pointer;
        margin-right: 5px;

        &:last-child {
          margin-right: 0;
        }

        &.active {
          color: @primary-color;
        }
      }
    }
    // .box {
    //   text-align: center;
    // }
  }
</style>
