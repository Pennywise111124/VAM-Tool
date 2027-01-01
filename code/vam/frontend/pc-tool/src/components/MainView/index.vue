<template>
    <div class="main-view">
        <div ref="dom" @click.capture="locate" @dblclick="zoomTo" style="height: 100%; width: 100%; position: relative"></div>
        <Labels :data="state.labels" v-show="editor.state.config.showLabel" />
        <Labels :data="state.lineLabels" />
        <IssuePin v-for="e in state.pins" :key="e.id" v-bind="e" />
        <!-- <Annotation :data="state.annotations" v-show="editor.state.config.showAnnotation" /> -->
        <slot name="info" v-if="$slots.info"></slot>
        <Info v-else />
        <Image2DMax />
        <slot name="editClass" v-if="$slots.editClass"></slot>
    </div>
</template>

<script setup lang="ts">
    import { onMounted, onBeforeUnmount, ref, reactive, computed, watch } from 'vue';
    import { Box, MainRenderView, Event } from 'pc-render';
    import { useInjectEditor } from '../../state';
    import * as _ from 'lodash';
    import * as THREE from 'three';

    import Labels from './Labels.vue';
    import IssuePin from '../../../../shared/IssuePin.vue';
    import { issues, spotsOn } from '../../../../shared/issues';
    import Annotation from './Annotation.vue';
    import Info from './Info.vue';
    import Image2DMax from '../ImgView/Image2DMax.vue';

    import { IUserData, IClassType, StatusType } from 'pc-editor';

    interface ILabel {
        name: string;
        x: number;
        y: number;
        scale: number;
    }

    let dom = ref<HTMLDivElement | null>(null);
    let editor = useInjectEditor();
    let pc = editor.pc;
    let view = {} as MainRenderView;
    function zoomTo(e: MouseEvent) {
        if (!editor.vam?.task || editor.state.status === StatusType.Create) return;
        const box = view.getObjectByCanvas(new THREE.Vector2(e.offsetX, e.offsetY));
        if (box instanceof Box) editor.vam.tools.zoomTo(box);
    }
    function locate(e:MouseEvent) {
        const session=editor.vam;
        const task=session?.task;
        if (!session || !task || task.permission.role!==task.state || !['review1','review2'].includes(task.state)) return;
        const frame=session.numberOf(editor.state.frames[editor.state.frameIndex]);
        const rect=dom.value!.getBoundingClientRect();
        const ray=new THREE.Raycaster();
        ray.setFromCamera(new THREE.Vector2(
            2*(e.clientX-rect.left)/rect.width-1, 1-2*(e.clientY-rect.top)/rect.height
        ),view.camera);
        const hit=ray.intersectObjects(pc.getAnnotate3D(),false)
            .map(h=>session.labels.find(l=>l.track===h.object.userData.trackId)).find(Boolean);
        let detail:any=null;
        if (hit) detail={frame,label_id:hit.id};
        else {
            // Raycaster's point is on the ray. Read the original sample from the vertex buffer.
            ray.params.Points={threshold:0.18};
            const sample=ray.intersectObjects(pc.groupPoints.children,false)[0];
            if (sample && sample.index!=null) {
                const xyz=(sample.object as THREE.Points).geometry.getAttribute('position');
                const {x,y,z}=new THREE.Vector3().fromBufferAttribute(xyz,sample.index);
                detail={frame,position:{x,y,z}};
            }
        }
        window.dispatchEvent(new CustomEvent('vam-anchor',{detail}));
    }
    let state = reactive({
        labels: [] as ILabel[],
        lineLabels: [] as ILabel[],
        pins: [] as { id: number; x: number; y: number }[],
        annotations: [] as any[],
    });

    let classTypeMap = computed(() => {
        let map = {} as Record<string, IClassType>;
        editor.state.classTypes.forEach((e) => {
            map[e.name] = e;
        });
        return map;
    });

    // let updateAnnotation = () => {
    //     if (!editor.state.config.showAnnotation) return;
    //     let data = editor.state.annotationInfos;
    //     let camera = view.camera;
    //     let matrix = new THREE.Matrix4();
    //     matrix.copy(camera.projectionMatrix);
    //     matrix.multiply(camera.matrixWorldInverse);

    //     let object3d = editor.pc.getAnnotate3D();
    //     let idMap: Record<string, THREE.Object3D> = {};
    //     object3d.forEach((obj) => {
    //         idMap[obj.uuid] = obj;
    //     });

    //     let annotations = [] as any[];
    //     let pos = new THREE.Vector3();
    //     data.forEach((e) => {
    //         if (e.position) {
    //             pos.copy(e.position);
    //         } else if (e.objectId) {
    //             let obj = idMap[e.objectId];
    //             if (!obj) return;
    //             pos.copy(obj.position);
    //         }

    //         pos.applyMatrix4(matrix);

    //         pos.x = ((pos.x + 1) / 2) * view.width;
    //         pos.y = (-(pos.y - 1) / 2) * view.height;

    //         let obj = {
    //             name: e.msg,
    //             x: pos.x,
    //             y: pos.y,
    //             scale: 1,
    //         };
    //         annotations.push(obj);
    //     });

    //     state.annotations = annotations;
    // };

    let updateLabel = () => {
        // if (!editor.state.config.showLabel) return;
        let measureLineObjects = editor.pc.groupTrack;
        let camera = view.camera;
        let matrix = new THREE.Matrix4();
        matrix.copy(camera.projectionMatrix);
        matrix.multiply(camera.matrixWorldInverse);

        let objects = pc.getAnnotate3D();

        let list: ILabel[] = [];
        let list1: ILabel[] = [];
        let pos = new THREE.Vector3();
        let pos1 = new THREE.Vector3();

        if (measureLineObjects.visible) {
            measureLineObjects.children.forEach((e) => {
                if (!e.visible) return;
                const size = e.scale.x;
                pos.set(0, 0, 0);
                pos.applyMatrix4(e.matrixWorld);
                pos.x += size;
                pos.applyMatrix4(matrix);
                pos.x = ((pos.x + 1) / 2) * view.width;
                pos.y = (-(pos.y - 1) / 2) * view.height;
                if (Math.abs(pos.z) > 1) return;
                let obj = {
                    name: size + 'm',
                    x: pos.x,
                    y: pos.y - 6,
                    scale: 1,
                };
                list1.push(obj);
            });
        }

        if (editor.state.config.showLabel) {
            objects.forEach((e) => {
                if (!e.visible || pc.isHidden(e)) return;
                let userData = e.userData as IUserData;
                let classType = userData.classType || '';
                let classConfig = editor.getClassType(userData);
                let className = classConfig
                    ? classConfig.label || classConfig.name || ''
                    : classType;

                pos.set(0, 0, 0);
                pos.applyMatrix4(e.matrixWorld);
                pos.applyMatrix4(matrix);
                pos.x = ((pos.x + 1) / 2) * view.width;
                pos.y = (-(pos.y - 1) / 2) * view.height;
                // pos.z = 0;

                if (Math.abs(pos.z) > 1) return;

                // let subId = (userData.id + '').slice(-4);
                let trackName = userData.trackName || '';
                let obj = {
                    name: editor.vam ? editor.vam.tools.textOf(e as Box) : classType ? `${className}-${trackName}` : `${trackName}`,
                    x: pos.x,
                    y: pos.y,
                    scale: 1,
                };
                list.push(obj);
            });
        }
        state.labels = list;
        state.lineLabels = list1;
    };

    /** Where the reviewer clicked in the point cloud */
    function updatePins() {
        const frame = editor.state.frames[editor.state.frameIndex];
        const spots = editor.vam?.task && frame ? spotsOn(editor.vam.numberOf(frame)) : [];
        state.pins = spots.flatMap(({ issue_id: id, anchor: { position } }) => {
            const spot = new THREE.Vector3(position.x, position.y, position.z).project(view.camera);
            return Math.abs(spot.z) > 1 ? [] : [{ id, x: ((spot.x + 1) / 2) * view.width, y: ((1 - spot.y) / 2) * view.height }];
        });
    }
    watch(issues, () => pc.render());

    function update() {
        updateLabel();
        updatePins();
        // updateAnnotation();
    }

    onMounted(() => {
        if (dom.value) {
            view = new MainRenderView(dom.value, pc, { name: 'main-view' });
            pc.addRenderView(view);
        }
        view.addEventListener(Event.RENDER_AFTER, update);
    });
    onBeforeUnmount(() => {
        view.removeEventListener(Event.RENDER_AFTER, update);
    });
</script>

<style lang="less">
    .main-view {
        height: 100%;
        position: relative;
        overflow: hidden;
    }

    .main-view-tool {
        position: absolute;
        right: 6px;
        top: 6px;
        width: 32px;
        background: #333333;
        border-radius: 4px;
        z-index: 1;

        .item {
            display: inline-block;
            width: 32px;
            height: 32px;
            font-size: 18px;
            padding: 6px;
            border-radius: 4px;
            background: #333333;
            color: white;
            cursor: pointer;

            &:hover,
            &.active {
                background: #ffffff4d;
            }
        }
    }
</style>
