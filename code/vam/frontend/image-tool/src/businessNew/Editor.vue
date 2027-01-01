<template>
  <div class="image-tool-editor" :class="{ 'vam-box-workspace': editor.bsState.vam?.kind === 'box2d' }">
    <Layout>
      <template #header><Header /></template>
      <template #tools>
        <VamRail v-if="editor.bsState.vam?.kind" :editor="editor" :mask="maskRef"><template #display><VamDisplay :mask="editor.bsState.vam.kind === 'mask2d'" /></template></VamRail>
        <Tool v-else-if="!vamRoute"/>
        <VamSettings v-if="editor.bsState.vam?.kind" :kind="editor.bsState.vam.kind" />
      </template>
      <div class="main-container">
        <div class="framesline-wrap" v-if="state.isSeriesFrame && editor.bsState.vam"><VamFrames /></div>
        <div class="editor-wrap">
          <MainView>
            <ObjectText />
            <VamIssues v-if="editor.bsState.vam?.kind === 'box2d'" />
            <EditClass v-if="!vamRoute"/>
            <MouseHelp />
          </MainView>
          <Mask v-show="false"></Mask>
          <VamMask ref="maskRef" />
        </div>
        <div class="framesline-wrap" v-if="state.isSeriesFrame && !editor.bsState.vam">
          <FrameLine />
        </div>
      </div>
      <template #operation><VamPanel :mask="maskRef" v-if="editor.bsState.vam?.kind" /><Operation v-else-if="!vamRoute" /></template>
      <template #mask><Loading /><OpenFailure v-if="vamRoute" /></template>
    </Layout>
    <Mask v-show="false"></Mask>
    <Modal />
  </div>
</template>

<script setup lang="ts">
  import VamRail from '../../../shared/VamRail.vue';
  import OpenFailure from '../../../shared/OpenFailure.vue';
  import VamSettings from '../../../shared/VamSettings.vue';
  import { ref, nextTick, onMounted, watch } from 'vue';
  import { useProvideBSEditor } from './context';
  import { Event as EditorEvent } from 'image-editor';
  import useFlow from './hook/useFlow';

  import Layout from './components/Layout/index.vue';
  import Mask from './components/Mask/index.vue';
  import VamFrames from './vam/VamFrames.vue';
  import VamPanel from './vam/VamPanel.vue';
  import VamIssues from './vam/VamIssues.vue';
  import VamMask from './vam/VamMask.vue';
  import VamDisplay from './vam/VamDisplay.vue';
  import { useDisplay } from './vam/display';
  import Header from './components/Header/index.vue';
  import Operation from './components/Operation/index.vue';
  import Confirm from './components/Modal/Confirm.vue';
  import HotkeyHelp from './components/Modal/HotkeyHelp/index.vue';

  import {
    MainView,
    Tool,
    MouseHelp,
    Modal,
    Loading,
    ObjectText,
    EditClass,
    FrameLine,
  } from 'image-ui/components';

  const maskRef = ref<any>();
  const vamRoute = new URLSearchParams(location.search).has('vamTaskId');
  const editor = useProvideBSEditor();
  const { state } = editor;
  if (vamRoute) useDisplay(editor);

  onMounted(() => {
    editor.registerModal('confirm', Confirm);
    editor.registerModal('HotkeyHelp', HotkeyHelp);
    watch(
      () => [state.isSeriesFrame],
      () => {
        nextTick(() => {
          editor.mainView.resize();
        });
      },
    );
  });

  editor.on(EditorEvent.INIT, () => {
    const flow = useFlow();
    flow?.init();
  });
</script>

<style src="./vam/BoxWorkspace.css"></style>

<style lang="less">
  .image-tool-editor:has(.vam-inspector) .layout-content { min-height:0; }
  .image-tool-editor {
    width: 100%;
    height: 100%;

    .main-container {
      display: flex;
      width: 100%;
      height: 100%;
      flex-direction: column;

      .editor-wrap {
        flex: 1;
        position: relative;
        background-color: #6a6a6a;
      }
      .framesline-wrap {
        position: relative;
        z-index: 5;
      }
    }
  }
</style>
