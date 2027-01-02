<!--
 * @Author: liujians
 * @Description: logo component
-->
<template>
  <div class="anticon" :class="getAppLogoClass">
    <div v-if="!getCollapsed" class="wrapper" style="width: 100%; margin-left: 7px">
      <button type="button" class="plain" aria-label="VAM home" @click="goHome">
        <img width="117" src="../../../assets/images/vam.svg" alt="" />
      </button>
    </div>
    <!-- One button for both states, so that it keeps the focus -->
    <button
      key="coll"
      type="button"
      class="plain coll"
      :style="getCollapsed ? { marginLeft: '7px' } : {}"
      :aria-label="getCollapsed ? 'Expand the menu' : 'Collapse the menu'"
      :title="getCollapsed ? 'Expand the menu' : 'Collapse the menu'"
      :aria-expanded="!getCollapsed"
      @click="handleColl"
    >
      <SvgIcon :style="{ fontSize: '20px', transform: getCollapsed ? 'rotate(180deg)' : 'none' }" name="menuIcon" />
    </button>
  </div>
</template>
<script lang="ts" setup>
  import { computed, unref } from 'vue';
  import { useGo } from '/@/hooks/web/usePage';
  import { useMenuSetting } from '/@/hooks/setting/useMenuSetting';
  import { useDesign } from '/@/hooks/web/useDesign';
  import { SvgIcon } from '/@/components/Icon';
  import { PageEnum } from '/@/enums/pageEnum';
  // import { useUserStore } from '/@/store/modules/user';

  const props = defineProps({
    /**
     * The theme of the current parent component
     */
    theme: { type: String, validator: (v: string) => ['light', 'dark'].includes(v) },
    /**
     * Whether to show title
     */
    showTitle: { type: Boolean, default: true },
    /**
     * The title is also displayed when the menu is collapsed
     */
    alwaysShowTitle: { type: Boolean },
  });

  const { prefixCls } = useDesign('app-logo');
  const { getCollapsedShowTitle, getCollapsed, toggleCollapsed } = useMenuSetting();
  // const userStore = useUserStore();
  const go = useGo();

  const getAppLogoClass = computed(() => [
    prefixCls,
    props.theme,
    { 'collapsed-show-title': unref(getCollapsedShowTitle) },
  ]);

  function goHome() {
    go(PageEnum.BASE_HOME);
  }

  function handleColl() {
    toggleCollapsed();
  }
</script>
<style lang="less" scoped>
  @prefix-cls: ~'@{namespace}-app-logo';

  .@{prefix-cls} {
    padding-left: 9px;
    transition: all 0.2s ease;
    display: flex;
    justify-content: space-between;
    align-items: center;

    .plain {
      padding: 0;
      border: 0;
      background: transparent;
      color: @primary-color;
      cursor: pointer;
    }

    .coll {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 32px;
      height: 32px;
    }

    .wrapper {
      display: flex;
      align-items: center;

      .title-text {
        background: linear-gradient(162.3deg, #57ccef 0%, #86e5c9 83.83%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-weight: bold;
        // text-fill-color: transparent;
      }
    }

    // &.light {
    //   border-bottom: 1px solid @border-color-base;
    // }

    &.collapsed-show-title {
      padding-left: 20px;
    }

    &.light &__title {
      color: @primary-color;
    }

    &.dark &__title {
      color: @white;
    }

    &__title {
      font-size: 16px;
      font-weight: 700;
      transition: all 0.5s;
      line-height: normal;
    }
  }
</style>
