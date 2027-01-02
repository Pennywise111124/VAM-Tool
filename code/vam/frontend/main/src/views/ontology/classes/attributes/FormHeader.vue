<template>
  <div :class="`${prefixCls}`">
    <button type="button" class="back" aria-label="Back" title="Back" @click="handleBack">
      <Icon icon="ic:outline-arrow-back" />
    </button>
    <span class="breadcrumb">{{ breadcrumb }}</span>
    <button
      v-show="!props.isDisabled"
      type="button"
      class="delete"
      aria-label="Delete"
      title="Delete"
      @click="handleDelete"
    >
      <img :src="deleteSvg" alt="" />
    </button>
  </div>
</template>
<script lang="ts" setup>
  import { unref, computed } from 'vue';
  import { useDesign } from '/@/hooks/web/useDesign';
  import Icon from '/@/components/Icon';
  import deleteSvg from '/@/assets/svg/ontology/delete.svg';
  import { getBreadcrumb } from './utils';

  const { prefixCls } = useDesign('formBack');
  const props = defineProps<{
    dataSchema?: any;
    indexList?: number[];
    isDisabled: boolean;
  }>();

  const breadcrumb = computed(() => {
    return getBreadcrumb(unref(props.dataSchema), unref(props.indexList), []);
  });

  const emits = defineEmits(['back', 'del']);
  const handleBack = () => {
    emits('back');
  };
  const handleDelete = () => {
    emits('del');
  };
</script>
<style lang="less" scoped>
  @prefix-cls: ~'@{namespace}-formBack';
  .@{prefix-cls} {
    display: inline-flex;
    align-items: center;
    width: 100%;

    .breadcrumb {
      flex: 1;
      margin: 0 12px;
      font-size: 14px;
      overflow: hidden;
      white-space: break-spaces;
      text-overflow: ellipsis;
      color: #333333;
    }

    .back {
      display: flex;
      justify-content: center;
      align-items: center;
      width: 24px;
      height: 24px;
      color: #5c5c61;
      cursor: pointer;
    }

    .delete {
      display: flex;
      justify-content: center;
      align-items: center;
      width: 24px;
      height: 24px;
      cursor: pointer;
    }
  }
</style>
