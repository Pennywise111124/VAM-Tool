<template>
  <div :class="`${prefixCls}`">
    <div class="docs-wrapper">
      <button type="button" class="guide" aria-label="Guide" @click="handleGoDocs">{{ type ? '?' : 'Guide ↗' }}</button>
    </div>
    <Divider />
    <Popover placement="rightBottom" trigger="click" v-model:visible="opened">
      <template #content>
        <button type="button" class="account-action" @keydown.esc="close" @click="handleGo(RouteEnum.PROFILE)">
          <Icon style="color: #5c5c61" size="16" icon="ion:person-circle" />
          {{ t('routes.profile.profile') }}
        </button>
        <Divider style="margin: 0" />
        <button type="button" class="account-action" @keydown.esc="close" @click="handleLoginOut">
          <Icon style="color: #5c5c61" icon="icomoon-free:exit" />
          {{ t('layout.header.dropdownItemLoginOut') }}
        </button>
      </template>
      <template #title>
        <div>
          <div class="text-center flex flex-col items-center">
            <!-- <img class="mb-2 mt-4 inline-block" width="36" :src="avatarUrl || ava" alt="" /> -->
            <ProfileAvatar
              class="mb-2 mt-4"
              :avatarUrl="avatarUrl"
              :nickname="nickname"
              :size="36"
            />
            <div class="w-60">{{ nickname }}</div>
            <!-- <div class="text-dark-50">{{ team?.name }}</div> -->
          </div>
        </div>
      </template>

      <button
        ref="trigger"
        type="button"
        class="panel flex items-center"
        :aria-label="'Account menu of ' + (nickname || '')"
        :aria-expanded="opened"
        @keydown.esc="close"
      >
        <!-- <img class="mr-2" width="36" :src="avatarUrl || ava" alt="" /> -->
        <ProfileAvatar class="mr-2" :avatarUrl="avatarUrl" :nickname="nickname" :size="31" />
        <div v-if="!type" class="panel-name">{{ nickname }}</div>
      </button>
    </Popover>
  </div>
</template>
<script lang="ts" setup>
  import { defineProps, onMounted, computed, ref } from 'vue';
  import { useI18n } from '/@/hooks/web/useI18n';
  import { useDesign } from '/@/hooks/web/useDesign';
  // import ava from '/@/assets/images/common/default-ava.png';
  import { useUserStore } from '/@/store/modules/user';
  import { useGo } from '/@/hooks/web/usePage';
  import { RouteEnum } from '/@/enums/routeEnum';
  import { Divider, Popover } from 'ant-design-vue';
  import { ProfileAvatar } from '/@@/ProfileAvatar';
  import Icon from '/@/components/Icon';

  const userStore = useUserStore();
  const { prefixCls } = useDesign('user-panel');
  const { t } = useI18n();
  // const user = userStore.getUserInfo || null;
  defineProps<{ type: boolean }>();
  const opened = ref(false);
  const trigger = ref<HTMLButtonElement>();
  function close() {
    opened.value = false;
    trigger.value?.focus();
  }
  function handleLoginOut() {
    opened.value = false;
    userStore.confirmLoginOut();
  }

  const avatarUrl = computed(() => {
    return userStore.getUserInfo?.avatarUrl;
  });
  const nickname = computed(() => {
    return userStore.getUserInfo?.nickname;
  });

  onMounted(async () => {});

  const go = useGo();
  const handleGo = (route: RouteEnum) => {
    opened.value = false;
    go(route);
  };

  const handleGoDocs = () => {
    window.open('/huong-dan.html');
  };
</script>
<style lang="less" scoped>
  @prefix-cls: ~'@{namespace}-user-panel';
  .@{prefix-cls} {
    width: calc(100% - 20px);
    color: #333;
    position: absolute;
    bottom: 10px;
    left: 10px;
    overflow: hidden;

    .team-action {
      flex: 1;
      margin-bottom: 24px;
      width: 100%;
      background: #e6f7fd;
      border-radius: 6px;
      box-sizing: border-box;
      font-size: 14px;
      text-align: center;
      cursor: pointer;
      line-height: 1;
      padding: 8px;
      color: #aaaaaa;

      .content-box {
        margin-top: 10px;

        .name {
          max-width: 119px;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
          font-size: 15px;
          color: #666666;
        }
      }
    }
    .guide { color:#086f63; background:#ebfaf6; border:0; border-radius:8px; padding:10px; cursor:pointer; }
    .docs-wrapper {
      .normal {
        background: url(../../../assets/images/doc_bg.png);
        width: 160px;
        height: 60px;
      }
      .mini {
      }
    }
    .panel {
      width: 100%;
      min-height: 36px;
      padding: 0 3px;
      border: 0;
      background: transparent;
      color: inherit;
      text-align: left;
      cursor: pointer;

      .panel-name {
        flex: 1;
        text-overflow: ellipsis;
        overflow: hidden;
      }
    }

    :global(.account-action) {
      display: block;
      width: 100%;
      min-height: 40px;
      padding: 0 12px;
      border: 0;
      background: transparent;
      text-align: left;
      cursor: pointer;
    }
    :global(.account-action:hover) {
      background: #eefaf7;
    }
    :global(.account-action:focus-visible) {
      outline-offset: -3px;
    }

    :global(.ant-popover-inner-content) {
      padding: 0;
      margin-top: 10px;
    }

    :global(.ant-popover-placement-rightBottom > .ant-popover-content > .ant-popover-arrow) {
      display: none;
    }
  }
</style>
