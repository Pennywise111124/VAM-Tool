<template>
  <button type="button" class="catalog-create">
    <PlusCircleFilled />
    <span>Create</span>
  </button>
</template>
<script lang="ts" setup>
  import { PlusCircleFilled } from '@ant-design/icons-vue';
</script>
<style lang="less" scoped>
  .catalog-create {
    display: inline-flex;
    justify-content: center;
    align-items: center;
    gap: 8px;
    height: 36px;
    padding: 0 16px;
    border-radius: 8px;
    font-size: 14px;
    font-weight: 600;
    background: @primary-color;
    color: white;
    cursor: pointer;
  }
</style>
