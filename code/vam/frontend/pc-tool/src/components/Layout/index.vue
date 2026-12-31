<template>
    <div class="layout-main-container">
        <div
            v-show="hasImages"
            :style="{ width: `${imgViewWidth}px` }"
            class="img-view-container"
        >
            <div v-show="state.config.showImgView" style="width: 100%; height: 100%">
                <slot name="img-view"></slot>
            </div>
            <div ref="handleImg" class="handle-line-img" title="Drag to resize, double-click for the usual size"></div>
            <div @click="toggleImgView" class="visible-handle img">
                <RightOutlined v-if="state.config.showImgView" />
                <LeftOutlined v-else />
            </div>
        </div>
        <div
            class="main-view-container"
            :style="{ right: `${mainViewRight}px`, bottom: `${sideViewHeight}px` }"
        >
            <div style="position: relative; width: 100%; height: 100%">
                <slot name="main-view"></slot>
            </div>
        </div>
        <div
            class="side-view-container"
            :style="{ height: `${sideViewHeight}px`, right: `${mainViewRight}px` }"
        >
            <div v-show="state.config.showSideView" style="width: 100%; height: 100%">
                <slot name="side-view"></slot>
            </div>
            <div ref="handleSide" class="handle-line-side" title="Drag to resize, double-click for the usual size"></div>
            <div @click="toggleSideView" class="visible-handle side">
                <DownOutlined v-if="state.config.showSideView" />
                <UpOutlined v-else />
            </div>
            <!-- <slot name="side-view"></slot> -->
        </div>
        <Modal />
    </div>
</template>

<script setup lang="ts">
    // import { PointCloud } from '../lib';
    import { reactive, computed, ref, watch, onMounted, nextTick } from 'vue';
    import { useInjectState } from '../../state';
    import { useInjectEditor } from '../../state';
    import { DownOutlined, LeftOutlined, RightOutlined, UpOutlined } from '@ant-design/icons-vue';
    import interact from 'interactjs';
    import { RenderView, SideRenderView, Image2DRenderView, MainRenderView } from 'pc-render';
    import * as _ from 'lodash';
    import Modal from '../Modal/index.vue';

    let state = useInjectState();
    let editor = useInjectEditor();
    // let toolWidth = 50;
    // The sizes stay as the person left them, for the next task too. A new name goes with new usual sizes.
    const SAVED = 'vam-panels-2';
    let saved: { imgViewWidth?: number; sideViewHeight?: number } = {};
    try {
        saved = JSON.parse(localStorage.getItem(SAVED) || '{}');
    } catch {
        // the usual sizes are fine
    }
    /** The usual sizes leave most of the window to the 3D view, where the boxes are drawn. */
    const share = (part: number, least: number, most: number) => Math.round(Math.min(most, Math.max(least, part)));
    const usual = {
        imgViewWidth: () => share(window.innerWidth * 0.115, 160, 230),
        sideViewHeight: () => share(window.innerHeight * 0.175, 140, 220),
    };
    let info = reactive({
        // The 3D view fills the center, the side views lie below it and the cameras on the right
        imgViewWidth: Math.max(saved.imgViewWidth || usual.imgViewWidth(), 100),
        sideViewHeight: Math.max(saved.sideViewHeight || usual.sideViewHeight(), 100),
        showBottomView: true,
        // operationWidth: 270,
    });
    //** useless now */
    function toggleSideView() {
        state.config.showSideView = !state.config.showSideView;
        if (info.sideViewHeight < 100) {
            info.sideViewHeight = usual.sideViewHeight();
        }
    }
    function toggleImgView() {
        state.config.showImgView = !state.config.showImgView;
        if (info.imgViewWidth < 100) {
            info.imgViewWidth = usual.imgViewWidth();
        }
    }

    onMounted(() => {
        initResize();
    });
    const handleSide = ref<HTMLElement | null>(null);
    const handleImg = ref<HTMLElement | null>(null);
    // let imgViewRight = toolWidth + info.imgViewWidth;
    // let operationRight = 0;
    let sideViewHeight = computed(() => (state.config.showSideView ? info.sideViewHeight : 0));
    let hasImages = computed(
        () => !state.config.showSingleImgView && editor.state.imgViews.length > 0,
    );
    let imgViewWidth = computed(() => {
        let value = 0;
        if (state.config.showImgView) value += info.imgViewWidth;
        return value;
    });
    let mainViewRight = computed(() => (hasImages.value ? imgViewWidth.value : 0));

    watch(
        () => [
            state.config.showImgView,
            state.config.showOperationView,
            state.config.showSideView,
            state.config.showSingleImgView,
            hasImages.value,
        ],
        () => {
            nextTick(() => {
                render();
            });
        },
    );

    const render = _.throttle(() => {
        editor.pc.renderViews.forEach((view: RenderView) => {
            if (view instanceof SideRenderView) {
                view.updateSize();
                view.fitObject();
            }
        });
        editor.pc.render();
    }, 30);
    /** Drags the edge of a panel: 'x' changes its width, 'y' its height */
    function addEventListenerResize(dom: HTMLElement, axis: 'x' | 'y', callBack: Function) {
        const at = (event: MouseEvent) => (axis === 'x' ? event.screenX : event.screenY);
        let start = 0;
        let size = 0;
        let moved = false;
        let onMouseDown = (event: MouseEvent) => {
            let parent = dom.parentElement;
            size = (axis === 'x' ? parent?.clientWidth : parent?.clientHeight) || 0;
            document.body.style.cursor = axis === 'x' ? 'ew-resize' : 'ns-resize';
            dom.classList.add('active');
            document.addEventListener('mousemove', onMouseMove);
            document.addEventListener('mouseup', onMouseUp);
            start = at(event);
            moved = false;
        };
        let onMouseMove = (event: MouseEvent) => {
            moved = true;
            size += start - at(event);
            start = at(event);
            callBack(size);
        };
        let onMouseUp = () => {
            document.body.style.cursor = '';
            dom.classList.remove('active');
            document.removeEventListener('mousemove', onMouseMove);
            document.removeEventListener('mouseup', onMouseUp);
            if (!moved) return;
            const key = axis === 'x' ? 'imgViewWidth' : 'sideViewHeight';
            saved[key] = info[key];
            localStorage.setItem(SAVED, JSON.stringify(saved));
        };
        const reset = () => {
            const key = axis === 'x' ? 'imgViewWidth' : 'sideViewHeight';
            delete saved[key];
            localStorage.setItem(SAVED, JSON.stringify(saved));
            callBack(usual[key]());
        };
        dom.addEventListener('mousedown', onMouseDown);
        dom.addEventListener('dblclick', reset);
        return () => {
            dom.removeEventListener('mousedown', onMouseDown);
            dom.removeEventListener('dblclick', reset);
        };
    }
    function initResize() {
        if (handleSide.value) {
            addEventListenerResize(handleSide.value, 'y', (height: number) => {
                info.sideViewHeight = height > 500 ? 500 : height < 100 ? 0 : height;
                state.config.showSideView = info.sideViewHeight >= 100;
                render();
            });
        }
        if (handleImg.value) {
            addEventListenerResize(handleImg.value, 'x', (width: number) => {
                info.imgViewWidth = width > 700 ? 700 : width < 100 ? 0 : width;
                state.config.showImgView = info.imgViewWidth >= 100;
                render();
            });
        }
    }
</script>

<style lang="less">
    .layout-main-container {
        width: 100%;
        height: 100%;
        position: relative;
        user-select: none;
        padding: 6px 0px;

        .img-view-container {
            position: absolute;
            top: 0px;
            right: 0px;
            width: 230px;
            bottom: 0px;
            z-index: 1;
            border-left: 3px solid transparent;
        }

        .side-view-container {
            position: absolute;
            left: 0px;
            right: 0px;
            height: 220px;
            bottom: 0px;
            border-top: 3px solid transparent;
        }

        .check-view-container {
            position: absolute;
            top: 0px;
            right: 220px;
            left: 0px;
            bottom: 0px;
            z-index: 100;
        }

        .main-view-container {
            position: absolute;
            top: 0px;
            right: 230px;
            left: 0px;
            bottom: 220px;
            background-color: black;
        }

        .handle-line-img {
            width: 6px;
            height: 100%;
            position: absolute;
            left: -5px;
            z-index: 2;
            top: 0;
            background-color: transparent;

            &.active {
                background-color: #2e8cf0;
            }

            &:hover {
                cursor: ew-resize;
                background-color: #2e8cf0;
            }
        }

        .handle-line-side {
            width: 100%;
            height: 6px;
            position: absolute;
            background-color: transparent;
            left: 0;
            top: -5px;
            z-index: 2;

            &.active {
                background-color: #2e8cf0;
            }

            &:hover {
                cursor: ns-resize;
                background-color: #2e8cf0;
            }
        }

        .visible-handle {
            position: absolute;
            background: #3a393e;
            padding: 10px 0;
            text-align: center;
            width: 18px;
            z-index: 1;
            cursor: auto;
            line-height: 24px;
            color: #aaaaaa;

            &:hover {
                background: #2b2a2e;
            }

            &.img {
                left: 0;
                top: 50%;
                transform: translate(-100%, -50%);
                border-bottom-left-radius: 10px;
                border-top-left-radius: 10px;
            }

            &.bottom {
                bottom: 0;
                left: 50%;
                transform: translateX(-50%);
                border-top-left-radius: 10px;
                border-top-right-radius: 10px;
            }

            &.side {
                left: 50%;
                top: 0;
                width: 44px;
                padding: 0;
                line-height: 18px;
                transform: translate(-50%, -100%);
                border-top-left-radius: 10px;
                border-top-right-radius: 10px;
            }
        }
    }
</style>
