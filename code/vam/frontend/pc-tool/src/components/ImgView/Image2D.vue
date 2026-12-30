<template>
    <div
        class="img-view"
        @dblclick="onDBClick"
        :style="{
            borderColor: state.config.imgRegionIndex === props.imgIndex ? '#1890ff' : '#2e2525',
        }"
    >
        <div class="head">
            <span
                class="btn drag"
                role="button"
                tabindex="0"
                data-camera="drag"
                title="Drag to move"
                :aria-label="`Move ${name}. Use the up and down arrow keys`"
                @dblclick.stop="null"
                @pointerdown.prevent.stop="emit('drag', $event)"
                @keydown.up.prevent.stop="emit('move', -1)"
                @keydown.down.prevent.stop="emit('move', 1)"
                ><DragOutlined
            /></span>
            <span
                class="btn"
                role="button"
                tabindex="0"
                title="Close"
                data-camera="close"
                @dblclick.stop="null"
                @click.stop="onClose"
                @keydown.enter.prevent.stop="onClose"
                ><CloseOutlined
            /></span>
            <span
                v-if="moved"
                class="btn"
                role="button"
                tabindex="0"
                title="Fit the image"
                data-camera="fit"
                @dblclick.stop="null"
                @click.stop="fit"
                @keydown.enter.prevent.stop="fit"
                ><CompressOutlined
            /></span>
            <span class="name" :title="name">{{ name }}</span>
            <span
                :class="state.config.imgRegionIndex === props.imgIndex ? 'icon active' : 'icon'"
                data-camera="eye"
                @dblclick.stop="null"
                @click.stop="showView"
            >
                <span class="eye-icon" :title="$$('show-camera')">
                    <EyeOutlined />
                </span>
            </span>
        </div>
        <div
            class="render"
            ref="dom"
            title="Double-click to enlarge"
            @wheel.prevent.stop="zoom"
            @pointerdown.prevent="pan"
            :style="height ? { height: `${height}px` } : { aspectRatio: state.config.aspectRatio }"
        ></div>
        <span
            class="resize"
            data-camera="resize"
            title="Drag to resize, double-click to reset"
            @dblclick.stop="emit('reset')"
            @pointerdown.prevent.stop="emit('resize', $event)"
        ></span>
    </div>
</template>

<script setup lang="ts">
    import { computed, onMounted, ref, onBeforeUnmount } from 'vue';
    import * as THREE from 'three';
    import { Image2DRenderView, PointsMaterial, Rect } from 'pc-render';
    import { useInjectState, useInjectEditor } from '../../state';
    import * as locale from './lang';

    import useUI from '../../hook/useUI';
    import useContextMenu from '../../hook/useContextMenu';
    import {
        CloseOutlined,
        DragOutlined,
        EyeOutlined,
        CompressOutlined,
    } from '@ant-design/icons-vue';
    import useInjectProxy from './useProxy';

    // ***************Props and Emits***************
    interface ImgViewProps {
        imgIndex: number;
        /** Height of the picture in px, 0 to follow the shape of the picture */
        height?: number;
    }

    const props = withDefaults(defineProps<ImgViewProps>(), {
        imgIndex: 0,
        height: 0,
    });

    const emit = defineEmits<{
        (e: 'close'): void;
        (e: 'drag', event: PointerEvent): void;
        (e: 'move', step: number): void;
        (e: 'resize', event: PointerEvent): void;
        (e: 'reset'): void;
    }>();
    // *********************************************

    let dom = ref<HTMLDivElement | null>(null);
    let editor = useInjectEditor();
    let pc = editor.pc;
    let view = {} as Image2DRenderView;
    let state = useInjectState();
    const name = computed(
        () => state.imgViews[props.imgIndex]?.name || `Camera ${props.imgIndex + 1}`,
    );
    let $$ = editor.bindLocale(locale);
    let { canOperate } = useUI();
    let { handleContext, clearContext } = useContextMenu();
    let renderProxy = useInjectProxy();

    onMounted(() => {
        // console.log('img view onMounted');
        if (dom.value) {
            let config = state.config;
            view = new Image2DRenderView(dom.value, pc, {
                name: `${config.imgViewPrefix}-${props.imgIndex}`,
                // actions: [],
                actions: ['render-2d-shape'],
                proxy: renderProxy,
            });
            view.renderBox = state.config.projectMap3d;
            view.renderRect = state.config.projectPoint4;
            view.renderBox2D = state.config.projectPoint8;

            view.id = `${config.imgViewPrefix}-${props.imgIndex}`;
            pc.addRenderView(view);

            // let info = get2DInfo(props.imgIndex);
            view.setOptions(state.imgViews[props.imgIndex]);
            view.renderPoints = false;

            handleContext(dom.value);
        }
    });

    onBeforeUnmount(() => {
        clearContext();
        release();

        pc.removeRenderView(view);
        renderProxy.removeView(view);
        view.destroy();
    });

    function showView() {
        let points = pc.groupPoints.children[0] as THREE.Points;
        let material = points.material as PointsMaterial;
        if (state.config.imgRegionIndex === props.imgIndex) {
            state.config.imgRegionIndex = -1;
            material.setUniforms({
                hasCameraRegion: -1,
            });
        } else {
            state.config.imgRegionIndex = props.imgIndex;
            let matrix = new THREE.Matrix4()
                .copy(view.camera.projectionMatrix)
                .multiply(view.camera.matrixWorldInverse);
            material.setUniforms({
                hasCameraRegion: 1,
                regionMatrix: matrix,
            });
        }
        pc.render();
    }

    function onClose() {
        if (state.config.imgRegionIndex === props.imgIndex) showView();
        emit('close');
    }

    // The picture moves and grows inside its window. The boxes on it are drawn with the same matrix.
    const moved = ref(false);
    const LARGEST = 20;
    function put(scale: number, x: number, y: number) {
        const { clientWidth: w, clientHeight: h } = dom.value as HTMLDivElement;
        // A quarter of the window always shows the picture.
        const hold = (at: number, size: number) =>
            Math.max(size * 0.25 - size * scale, Math.min(size * 0.75, at));
        // prettier-ignore
        view.containerMatrix.set(scale, 0, 0, hold(x, w), 0, scale, 0, hold(y, h), 0, 0, 1, 0, 0, 0, 0, 1);
        moved.value = scale !== 1 || Math.abs(x) + Math.abs(y) > 1;
        view.render();
    }
    function fit() {
        put(1, 0, 0);
    }
    function zoom(e: WheelEvent) {
        const m = view.containerMatrix.elements;
        const scale = Math.max(1, Math.min(LARGEST, m[0] * (e.deltaY > 0 ? 1 / 1.15 : 1.15)));
        if (scale === 1) return fit();
        const box = (dom.value as HTMLDivElement).getBoundingClientRect();
        const [x, y] = [e.clientX - box.left, e.clientY - box.top];
        const k = scale / m[0];
        put(scale, x - (x - m[12]) * k, y - (y - m[13]) * k);
    }
    let release = () => {};
    function pan(start: PointerEvent) {
        release();
        const m = view.containerMatrix.elements.slice();
        let far = false;
        const move = (e: PointerEvent) => {
            const [x, y] = [e.clientX - start.clientX, e.clientY - start.clientY];
            // A hand that shakes during a double-click does not move the picture.
            far = far || Math.hypot(x, y) > 4;
            if (far) put(m[0], m[12] + x, m[13] + y);
        };
        release = () => {
            window.removeEventListener('pointermove', move);
            window.removeEventListener('pointerup', release);
            window.removeEventListener('pointercancel', release);
        };
        window.addEventListener('pointermove', move);
        window.addEventListener('pointerup', release);
        window.addEventListener('pointercancel', release);
    }

    function onDBClick() {
        if (!canOperate()) return;
        editor.viewManager.showSingleImgView(props.imgIndex);
    }

    function rand(start: number, end: number) {
        return Math.round(start + (end - start) * Math.random());
    }
</script>

<style lang="less" scoped>
    /* The window of a camera follows the image window of CVAT (MIT), the eye is the one of Xtreme1. */
    .img-view {
        position: relative;
        box-sizing: border-box;
        width: 100%;
        /* In a narrow column the cameras lie below each other. */
        min-width: min(100%, 158px);
        border: 2px solid #2e2525;
        color: white;

        .render {
            position: relative;
            cursor: grab;
            touch-action: none;

            &:active {
                cursor: grabbing;
            }
        }

        .head {
            position: relative;
            z-index: 1;
            display: flex;
            align-items: center;
            gap: 2px;
            height: 30px;
            padding: 0 1px 0 3px;
            background: #3a393e;
        }

        .btn {
            display: flex;
            flex: none;
            align-items: center;
            justify-content: center;
            width: 24px;
            height: 24px;
            border-radius: 6px;
            font-size: 15px;
            opacity: 0.75;
            cursor: pointer;

            &:hover {
                background: #57565c;
                opacity: 1;
            }
            &:focus-visible {
                outline: 2px solid #ffce76;
                opacity: 1;
            }
        }
        .drag {
            cursor: move;
            touch-action: none;
        }

        .name {
            flex: 1;
            min-width: 0;
            overflow: hidden;
            font-size: 12px;
            text-align: center;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .icon {
            display: flex;
            flex: none;
            align-items: center;
            height: 24px;
            padding: 0 6px;
            border-radius: 4px;
            background: #333333;
            font-size: 16px;
            cursor: pointer;

            &.active {
                color: #40a9ff;
            }
            .eye-icon {
                display: inline-block;
            }
        }

        .resize {
            position: absolute;
            right: 0;
            bottom: 0;
            z-index: 1;
            width: 18px;
            height: 18px;
            cursor: se-resize;
            touch-action: none;

            &::after {
                position: absolute;
                right: 3px;
                bottom: 3px;
                width: 9px;
                height: 9px;
                border-right: 2px solid #fff;
                border-bottom: 2px solid #fff;
                filter: drop-shadow(0 0 1px #000);
                content: '';
            }
        }
    }
</style>
