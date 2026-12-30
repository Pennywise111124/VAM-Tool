<template>
    <div class="main-container">
        <VamFrames v-if="state.isSeriesFrame && inTask" />
        <div class="layout-wrap">
            <Layout>
                <template #main-view>
                    <MainView>
                        <template #editClass><EditClass v-if="!editor.bsState.vamMessage" /></template>
                    </MainView>
                </template>
                <template #img-view><ImgView /></template>
                <template #side-view><SideView /></template>
            </Layout>
        </div>
        <div class="frame-wrap" v-if="state.isSeriesFrame && !inTask">
            <TimeLine :config="{ noModelTrack: true }" />
        </div>
    </div>
</template>

<script setup lang="ts">
    import { computed } from 'vue';
    import Layout from '../Layout/index.vue';
    import MainView from '../MainView/index.vue';
    import ImgView from '../ImgView/index.vue';
    import SideView from '../SideView/index.vue';
    import EditClass from '../EditClass/bs/main.vue';
    import VamFrames from '../../vam/VamFrames.vue';
    import TimeLine from '../TimeLine/index.vue';
    import { useInjectEditor } from '../../state';
    const editor = useInjectEditor();
    const { state } = editor;
    const inTask = computed(() => !!editor.bsState.vamMessage && !!editor.vam?.task);
</script>

<style lang="less">
    .main-container {
        display: flex;
        flex-direction: column;

        .layout-wrap {
            flex: 1;
            position: relative;
        }
    }
</style>
