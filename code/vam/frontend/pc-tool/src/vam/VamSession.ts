import { MAP_KINDS, readLabels, startAtIssue } from '../../../shared/work';
import type { Source } from '../../../shared/results';
import * as THREE from 'three';
import { Box } from 'pc-render';
import { Event, IClassType, IDataResource, IFrame, IObject, SourceType, StatusType, utils } from 'pc-editor';
import type Editor from '../common/Editor';
import modes from '../config/mode';
import VamTools from './VamTools';
import { VamPart, partOf } from './part';
import { nearest } from '../../../shared/shapes';
import { Definition, Values, fill, noted, same } from '../../../shared/attributes';
import { uncovered } from '../../../shared/tracks';
import { startAutosave } from '../../../shared/autosave';
import { settings } from '../../../shared/settings';
import { WorkClock } from '../../../shared/worktime';
import { VamError, VamLease, vam, vamFile, vamMessage } from '../../../shared/vam';

const COLORS: Record<string, string> = {
    vehicle: '#ffb300',
    pedestrian: '#e91e63',
    cyclist: '#00bcd4',
    sign: '#8bc34a',
    road_surface: '#90a4ae',
    building: '#a1887f',
    vegetation: '#2e7d32',
    lane: '#42a5f5',
    lane_line: '#fff176',
    road_edge: '#ff7043',
    crosswalk: '#ba68c8',
    speed_bump: '#ffa726',
    stop_sign: '#ef5350',
};
/** What an HD map task (kind lane) is made of */
/** Smaller differences come from drawing and are not a change, in metres and radians */
const SAME = 1e-6;

interface IKeyframe {
    frame: number;
    center?: number[];
    /** w, x, y, z */
    rotation?: number[];
    size?: number[];
    occluded: boolean;
    outside: boolean;
    /** Attributes that may differ between frames */
    attributes?: Values;
}
interface ILabel {
    id: string;
    rev: number;
    /** Name of the object in the editor. A shape of one frame has none on the server and uses its own id. */
    track: string;
    single: boolean;
    source: Source;
    classKey: string;
    size: number[];
    keyframes: IKeyframe[];
    /** Boxes the server worked out between two key frames. They are shown and never saved as they are. */
    computed: IKeyframe[];
    excluded: number[];
    /** Attributes that are the same on every frame */
    attributes: Values;
    group?: number;
}

interface IRequest {
    client_op: string;
    task_rev: number;
    ops: any[];
    point_files?: { frame: number; upload_id: string }[];
    /** Working time in ops, for this page only */
    times: Map<string, number>;
}

/**
 * Everything the LiDAR tool does differently when it is opened with vamTaskId.
 * Files, labels and saving go through /api/vam/v1 and never through the original annotation routes.
 */
export default class VamSession {
    private editor: Editor;
    taskId: string;
    lease: VamLease;
    tools: VamTools;
    task: any;
    /** Labels that are not boxes: points in 3D segmentation, lines and areas in an HD map */
    part?: VamPart;
    taskRev = 0;
    labels: ILabel[] = [];
    /** 'interpolate' when the server fills in boxes */
    boxMode = '';
    /** New boxes are for one frame only, instead of an object that goes on */
    single = false;
    private frameOf: Record<string, any> = {};
    /** Label that each box was in at the last save. A box that was read keeps the label in its own id. */
    private homes: Map<string, string> = new Map();
    /** Boxes of one frame keep the name they have in the editor, the server only knows the label. */
    private trackOfLabel: Map<string, string> = new Map();
    /** A request without an answer. It is sent again as it was, before anything new. */
    private waiting?: IRequest;
    /** Working time of each object */
    private clock: WorkClock<string> = new WorkClock<string>(() => this.canSave && !this.answering);

    constructor(editor: Editor, taskId: string) {
        this.editor = editor;
        this.taskId = taskId;
        this.tools = new VamTools(editor, this);
        this.lease = new VamLease(taskId, (error) => this.readOnly(vamMessage(error)));
    }
    numberOf(frame: IFrame): number {
        return this.frameOf[frame.id].frame;
    }
    locked = false;
    private opened = false;
    answering = false;
    get unconfirmed() { return !!this.waiting; }
    /** Frames where a filled 3D box moves with the car, because nobody knows how the car stood */
    get missingPoses(): number[] {
        return this.task.frames.filter((e: any) => !e.pose).map((e: any) => e.frame);
    }
    get canSave() {
        return this.opened && !this.locked && !!this.lease.leaseId;
    }

    async open() {
        const { editor } = this;
        this.task = await vam('GET', `/tasks/${this.taskId}`);
        const { task } = this;
        await startAtIssue(task,editor.bsState.query);
        this.part = partOf(this, editor);
        if (task.kind !== 'box3d' && !this.part) throw new Error('This task cannot be opened in the LiDAR editor');
        const frames: IFrame[] = task.frames.map((frame: any) => {
            const cloud = frame.assets.find((e: any) => e.asset_key === 'cloud');
            if (!cloud) throw new Error(`Frame ${frame.frame} has no point cloud`);
            this.frameOf[cloud.data_id] = frame;
            return {
                id: String(cloud.data_id),
                datasetId: String(cloud.dataset_id),
                pointsUrl: '',
                queryTime: '',
                loadState: '',
                needSave: false,
                classifications: [],
                dataStatus: 'VALID',
                annotationStatus: 'NOT_ANNOTATED',
                skipped: false,
                // Without this list the tool asks an original route for model runs.
                sources: [
                    { name: 'VAM', sourceId: editor.state.config.withoutTaskId, sourceType: SourceType.DATA_FLOW },
                ],
            } as IFrame;
        });
        await this.loadClasses(frames[0].datasetId as string);
        if (this.part && !this.part.ready) {
            this.readOnly('Labels of this type cannot be drawn yet');
        } else if (task.permission.can_edit) {
            try {
                await this.lease.acquire();
            } catch (e: any) {
                if (!(e instanceof VamError) || e.uncertain) throw e;
                this.readOnly(vamMessage(e));
            }
        } else {
            this.readOnly(task.lease_owner_name ? task.lease_owner_name + ' is editing' : 'You can view this task but not edit it');
        }
        // The labels are read after the lease, so nobody can change them in between.
        await this.loadLabels();
        editor.state.isSeriesFrame = true;
        editor.setFrames(frames);
    }
    /** Lets the person draw, once the first frame is there */
    begin() {
        this.opened = true;
        const load = this.editor.loadFrame.bind(this.editor);
        this.editor.loadFrame = async (index, ...rest) => {
            const moved = index !== this.editor.state.frameIndex;
            if (moved) await this.fill();
            await load(index, ...rest);
            // Back to the distance of the first view, 100 m above the vehicle, from the side the person looks.
            if (moved && !settings.keepZoom && index === this.editor.state.frameIndex) (this.editor.viewManager.getMainView() as any).focusNear(new THREE.Vector3(), 100);
        };
        this.autosave();
        const touch = ({ data }: any) => data.type !== 'visible' && this.clock.touch(...data.objects.map((e: any) => () => e.userData.trackId));
        [Event.ANNOTATE_ADD, Event.ANNOTATE_CHANGE, Event.ANNOTATE_TRANSFORM_CHANGE, Event.ANNOTATE_REMOVE].forEach((e) => this.editor.addEventListener(e, touch));
        this.clock.start();
        if (!this.canSave) return;
        if (this.missingPoses.length)
            this.editor.showMsg('warning', `Frames ${this.missingPoses.join(', ')} have no vehicle pose. Boxes filled in there move with the vehicle, so check them.`);
        this.editor.setMode(modes.vam);
        this.editor.bsState.vamMessage = `Task ${this.taskId} · Editing`;
        window.dispatchEvent(new CustomEvent('vam-refresh'));
    }

    private async loadClasses(datasetId: string) {
        const { project_id, class_version, kind } = this.task;
        const query = `class_version=${encodeURIComponent(class_version)}`;
        const { classes } = await vam('GET', `/projects/${project_id}/classes?${query}`);
        const types: IClassType[] = [];
        classes.forEach((e: any) => {
            const mapping = e.mappings.find((m: any) => String(m.dataset_id) === datasetId);
            // The dataset has no class for parts of a map, so those go by their own key.
            const isMap = kind === 'lane';
            if (!(isMap ? MAP_KINDS : [kind]).some((k) => e.kinds.includes(k)) || !(mapping || isMap)) return;
            const color = COLORS[e.key] || '#b39ddb';
            types.push({ id: isMap ? e.key : String(mapping.class_id), label: e.key, name: e.name, color, attrs: [], attributes: e.attributes || [] } as any);
        });
        if (types.length === 0) throw new Error('The classes of this task are not matched to the dataset');
        this.editor.setClassTypes(types);
        this.editor.state.currentClass = types[0].id;
    }

    /** Read again after a save, the labels must still be the ones of that save, or somebody else's work would be taken for ours. */
    private async loadLabels(saved?: number) {
        const answer = await readLabels(this);
        if (saved !== undefined && answer.task_rev !== saved) {
            this.waiting = undefined;
            throw new VamError(409, 'STALE_REV', 'Somebody else saved after this');
        }
        this.boxMode = answer.box_mode || '';
        this.taskRev = answer.task_rev;
        if (this.part) await this.part.load(answer.labels);
        window.dispatchEvent(new CustomEvent('vam-labels-loaded'));
        if (this.part) return;
        this.labels = answer.labels.map((e: any) => ({
            id: e.id,
            rev: e.rev,
            track: this.trackOfLabel.get(e.id) || e.track || e.id,
            single: !e.track,
            source: e.source,
            classKey: e.class,
            size: e.data.size,
            keyframes: e.data.keyframes,
            computed: e.interpolated || [],
            excluded: e.data.excluded_frames,
            attributes: e.data.attributes || {},
            group: e.data.group,
        }));
    }

    async loadFrameConfig(frame: IFrame): Promise<IDataResource> {
        const { frame: number, assets } = this.frameOf[frame.id];
        const file = (asset: any) =>
            vamFile(`/sequences/${this.task.sequence_id}/files/${encodeURIComponent(asset.file_key)}`);
        const images = assets.filter((e: any) => e.asset_key === 'image');
        const cloud = assets.find((e: any) => e.asset_key === 'cloud');
        const cameras: any[] = [];
        const files = await Promise.all(
            images.map(async (image: any, index: number) => {
                const calibration = assets.find(
                    (e: any) => e.asset_key === 'calibration' && e.sensor_key === image.sensor_key,
                );
                if (calibration) {
                    const all = JSON.parse(await (await file(calibration)).text());
                    cameras[index] = Array.isArray(all) ? all[all.length === 1 ? 0 : index] : all;
                }
                const url = URL.createObjectURL(await file(image));
                return { dirName: `image${index}`, name: image.sensor_key, url };
            }),
        );
        const points = { dirName: 'point_cloud', name: cloud.name, url: URL.createObjectURL(await file(cloud)) };
        const info = utils.createViewConfig([...files, points], cameras);
        return {
            pointsUrl: info.pointsUrl,
            pointsData: {},
            viewConfig: info.config,
            time: 0,
            name: `Frame ${number}`,
        } as IDataResource;
    }

    frameObjects(frames: IFrame[]) {
        const objectsMap: Record<string, IObject[]> = {};
        const classificationMap: Record<string, any> = {};
        // Short numbers to show, the server's names are too long to read next to a box.
        const numbers = new Map<string, string>();
        this.labels.forEach((e) => numbers.has(e.track) || numbers.set(e.track, `${numbers.size + 1}`));
        this.editor.idCount = numbers.size + 1;
        frames.forEach((frame) => {
            classificationMap[frame.id] = {};
            objectsMap[frame.id] = [];
            this.labels.forEach((label) => {
                const keyframe = this.keyframeAt(label, frame);
                // A frame out of the scene has no box. The closest one is shown in grey, so it can be brought back.
                const source = keyframe?.outside ? nearest(label.keyframes, keyframe.frame) : keyframe;
                if (!keyframe || !source) return;
                const [x, y, z] = source.center as number[];
                const [w, qx, qy, qz] = source.rotation as number[];
                const [length, width, height] = source.size || label.size;
                const angles = new THREE.Euler().setFromQuaternion(new THREE.Quaternion(qx, qy, qz, w));
                const classType = this.editor.state.classTypes.find((e) => e.label === label.classKey);
                objectsMap[frame.id].push({
                    id: `${label.id}@${keyframe.frame}`,
                    objType: '3D_BOX',
                    trackId: label.track,
                    trackName: numbers.get(label.track),
                    classId: classType?.id,
                    sourceId: this.editor.state.config.withoutTaskId,
                    sourceType: SourceType.DATA_FLOW,
                    center3D: new THREE.Vector3(x, y, z),
                    rotation3D: new THREE.Vector3(angles.x, angles.y, angles.z),
                    size3D: new THREE.Vector3(length, width, height),
                    occluded: keyframe.occluded,
                    outside: keyframe.outside,
                    computed: label.computed.includes(keyframe),
                    single: label.single,
                    fixed: { ...label.attributes },
                    values: { ...keyframe.attributes },
                    group: label.group,
                } as any);
            });
        });
        return { objectsMap, classificationMap, queryTime: '' };
    }
    private keyframeAt(label: ILabel, frame: IFrame) {
        const at = (e: IKeyframe) => e.frame === this.numberOf(frame);
        return label.keyframes.find(at) || label.computed.find(at);
    }
    /** The box as it is now. It has its own size, so it does not need the one of the track. */
    shapeOf(box: Box) {
        return toKeyframe(this.numberOf((box as any).frame), box, [0, 0, 0]);
    }
    /** The box the server worked out for this frame, if it has one */
    served(box: Box): IKeyframe | undefined {
        const frame = this.numberOf((box as any).frame);
        const label = this.labels.find((e) => e.track === box.userData.trackId);
        const computed = label?.computed.find((e) => e.frame === frame);
        return computed && { ...computed, size: computed.size || label!.size };
    }
    /** What a computed box is compared with: as it was when it stopped being a key frame, or as the server worked it out */
    origin(box: Box): IKeyframe | undefined {
        return box.userData.dropped || this.served(box);
    }
    /** True when nobody moved the box after the server worked it out or after it stopped being a key frame */
    isComputed(box: Box) {
        if (!box.userData.computed) return false;
        const origin = this.origin(box);
        return !origin || toKeyframe(origin.frame, box, [], origin) === origin;
    }
    /** After a save the boxes between the key frames are new, and some of them may have become key frames. */
    private refreshComputed(before: ILabel[]) {
        const { editor } = this;
        const { dataManager } = editor;
        let steps = 0;
        const changed: Box[] = [];
        editor.state.frames.forEach((frame) => {
            const now = this.numberOf(frame);
            const boxes = (dataManager.getFrameObject(frame.id) || []).filter((e) => e instanceof Box) as Box[];
            const gone: Box[] = [];
            const fresh: Box[] = [];
            this.labels.forEach((label) => {
                const keyframe = this.keyframeAt(label, frame);
                const isKey = !!keyframe && label.keyframes.includes(keyframe);
                const box = boxes.find((e) => e.userData.trackId === label.track);
                if (!box) {
                    // A new box looks like the ones the object has on other frames.
                    const like = this.boxes().find((e) => e.userData.trackId === label.track) as Box | undefined;
                    if (!keyframe || keyframe.outside || !like) return;
                    const created = new Box();
                    created.userData = JSON.parse(JSON.stringify({ ...like.userData, id: created.uuid, backId: '', pointN: 0 }));
                    Object.assign(created.userData, { occluded: keyframe.occluded, outside: false, computed: !isKey, dropped: undefined, values: { ...keyframe.attributes } });
                    place(created, keyframe, label.size);
                    fresh.push(created);
                    return;
                }
                if (!box.userData.computed) return;
                const old = before.find((e) => e.id === label.id)?.computed.find((e) => e.frame === now);
                const { dropped } = box.userData;
                const from = dropped || old;
                const moved = !!from && toKeyframe(now, box, label.size, from) !== from;
                // It stopped being a key frame while the save was on its way, and the next save tells the server.
                if (isKey && dropped && !moved) return;
                if (isKey) box.userData.computed = false;
                // Somebody may have moved it while the save was on its way.
                else if (moved) return;
                else if (keyframe) {
                    place(box, keyframe, label.size);
                    box.userData.occluded = keyframe.occluded;
                    box.userData.values = { ...keyframe.attributes };
                    delete box.userData.dropped;
                } else {
                    gone.push(box);
                    return;
                }
                changed.push(box);
            });
            if (gone.length) dataManager.removeAnnotates(gone, frame);
            if (fresh.length) dataManager.addAnnotates(fresh, frame);
            changed.push(...fresh);
            steps += gone.length + fresh.length;
        });
        editor.updateObjectRenderInfo(changed);
        // The earlier steps speak of boxes that are not there any more.
        if (steps) editor.cmdManager.reset();
        window.dispatchEvent(new CustomEvent('vam-refresh'));
    }

    /** Attributes that the project declared for the class of a box */
    definitions(box: Box): Definition[] {
        return (this.editor.getClassType(this.editor.getObjectUserData(box)) as any)?.attributes || [];
    }
    /** One operation for each frame that differs from the server's labels */
    private diff() {
        if (this.part) return this.part.diff();
        const { editor } = this;
        const drawn = new Map<string, { classKey: string; single: boolean; boxes: Map<number, Box>; computed: Set<number>; sample: Box }>();
        editor.state.frames.forEach((frame) => {
            (editor.dataManager.getFrameObject(frame.id) || []).forEach((object) => {
                if (!(object instanceof Box)) return;
                const { frame: number } = this.frameOf[frame.id];
                const userData = editor.getObjectUserData(object);
                const classKey = editor.getClassType(userData)?.label;
                if (!classKey) throw new Error(`Choose a class for the box on frame ${number}`);
                const trackId = userData.trackId as string;
                const track = drawn.get(trackId) || { classKey, single: !!userData.single, boxes: new Map(), computed: new Set(), sample: object };
                if (track.boxes.has(number) || track.computed.has(number)) throw new Error(`An object has two boxes on frame ${number}`);
                if (this.isComputed(object)) track.computed.add(number);
                else track.boxes.set(number, object);
                drawn.set(trackId, track);
            });
        });
        const ops: any[] = [];
        const outside = (box: Box) => !!box.userData.outside;
        drawn.forEach(({ classKey, single, boxes, computed, sample }, trackId) => {
            const definitions = this.definitions(sample);
            const { fixed = {}, group } = sample.userData;
            const attributes = fill(definitions, fixed, false);
            const describe = (frame: number, box: Box, size: number[], before?: IKeyframe) =>
                noted(definitions, toKeyframe(frame, box, size, before), before, box.userData, false);
            const label = this.labels.find((e) => e.track === trackId);
            const shown = [...boxes.values()].find((e) => !outside(e));
            const kept = label?.computed.some((e) => computed.has(e.frame));
            if (!shown && !kept) throw new Error('Each object needs at least one frame in the scene');
            if (!label) {
                if (!shown) return;
                const id = THREE.MathUtils.generateUUID().toLowerCase();
                if (single) this.trackOfLabel.set(id, trackId);
                const size = shown.scale.toArray();
                const keyframes = [...boxes].map(([frame, box]) => describe(frame, box, size));
                const about = { ...(Object.keys(attributes).length ? { attributes } : {}), ...(group ? { group } : {}) };
                ops.push({
                    op: 'create',
                    base_rev: 0,
                    id,
                    kind: 'box3d',
                    class: classKey,
                    ...(single ? {} : { track: trackId }),
                    source: 'manual',
                    data: { space: 'ego', size, ...about, excluded_frames: [], keyframes },
                });
                return;
            }
            const base = { id: label.id, base_rev: label.rev };
            // Other frames can only be added once the box is an object that goes on.
            if (label.single && !single) ops.push({ op: 'update', ...base, track: trackId });
            if (classKey !== label.classKey) ops.push({ op: 'update', ...base, class: classKey });
            const isSame = same(definitions, label.attributes, fixed, false);
            if (!isSame || label.group !== group) {
                ops.push({ op: 'update', ...base, data: { ...(isSame ? {} : { attributes }), group: group || null } });
            }
            // Boxes in the scene go first and lost frames last, so the track never runs out of boxes on the way.
            const ordered = [...boxes].sort((a, b) => Number(outside(a[1])) - Number(outside(b[1])));
            ordered.forEach(([frame, box]) => {
                const own = label.keyframes.find((e) => e.frame === frame);
                const now = describe(frame, box, label.size, own || label.computed.find((e) => e.frame === frame));
                if (now === own) return;
                const op = label.excluded.includes(frame) ? 'restore_frame' : 'update';
                ops.push({ op, ...base, data: { keyframes: [now] } });
            });
            label.keyframes.forEach(({ frame }) => {
                if (computed.has(frame)) ops.push({ op: 'remove_keyframe', frame, ...base });
            });
            const all = this.boxMode === 'interpolate' ? editor.state.frames.map((e) => this.numberOf(e)) : [];
            const marks = [...boxes].map(([frame, box]) => ({ frame, outside: outside(box) }));
            [...label.keyframes, ...label.computed].forEach(({ frame }) => {
                if (boxes.has(frame) || computed.has(frame)) return;
                [frame, ...uncovered(label.keyframes, marks, frame, all).filter((e) => !label.excluded.includes(e))].forEach((e) =>
                    ops.push({ op: 'delete', scope: 'frame', frame: e, ...base }),
                );
            });
        });
        this.labels.forEach(({ id, rev, track }) => {
            if (!drawn.has(track)) ops.push({ op: 'delete', scope: 'track', id, base_rev: rev });
        });
        return ops;
    }

    private boxes() {
        const { state, dataManager } = this.editor;
        return state.frames.flatMap((e) => dataManager.getFrameObject(e.id) || []);
    }

    /**
     * Saves before another frame opens, so a new or changed track is already there.
     * A save that needs an answer from the person waits for the Save button.
     */
    private async fill() {
        if (this.boxMode !== 'interpolate' || !this.changed() || this.waiting) return;
        if (!this.held()) await this.save(true);
    }
    private changed() {
        return this.canSave && this.editor.state.frames.some((e) => e.needSave);
    }
    /** What a save asks the person about before it goes to the server */
    private asks(ops: any[]) {
        // A box that went to another track is still there, so a merge is not a loss.
        const kept = new Set(this.boxes().map((e) => this.homes.get(e.uuid) || e.uuid.split('@')[0]));
        return {
            lost: ops.filter((e) => e.scope === 'track' && !kept.has(e.id)).length,
            restored: ops.filter((e) => e.op === 'restore_frame').map((e) => e.data.keyframes[0].frame),
        };
    }
    /** Why only the person can save this, or an empty text */
    private held(): string {
        if (this.waiting) return 'The last save was not confirmed. Click Save to send it again';
        try {
            const { lost, restored } = this.asks(this.diff());
            return lost || restored.length ? 'Not saved automatically. Click Save to confirm what was deleted' : '';
        } catch (e: any) {
            return `Not saved automatically. ${vamMessage(e)}`;
        }
    }
    private autosave() {
        const { editor } = this;
        startAutosave({
            changed: () => this.changed(),
            busy: () => editor.bsState.saving || this.answering || editor.state.status !== StatusType.Default,
            held: () => this.held(),
            save: () => this.save(true),
            tell: (message) => editor.showMsg('warning', message),
        });
    }

    async save(quiet = false) {
        const { editor } = this;
        const { bsState } = editor;
        if (bsState.saving || this.answering) return false;
        if (!this.canSave) {
            editor.showMsg('warning', 'You are in view mode, so nothing was saved');
            return false;
        }
        bsState.saving = true;
        try {
            if (this.waiting) await this.push(this.waiting);
            const ops = this.diff();
            const { lost, restored } = this.asks(ops);
            const notes: string[] = [];
            if (lost > 0) notes.push(`${lost} object(s) will be deleted on every frame of the task.`);
            if (restored.length > 0) notes.push(`Deleted boxes are drawn again on frames ${restored.join(', ')}.`);
            if (notes.length > 0) {
                const agreed = await editor
                    .showConfirm({ title: 'Confirm before saving', subTitle: notes.join(' ') })
                    .then(
                        () => true,
                        () => false,
                    );
                if (!agreed) return false;
            }
            if (ops.length > 0) {
                const client_op = THREE.MathUtils.generateUUID();
                const times = this.clock.note(ops, ({ id, track }) => this.labels.find((e) => e.id === id)?.track || this.trackOfLabel.get(id) || track);
                await this.push({ client_op, task_rev: this.taskRev, ops, ...(await this.part?.files?.(ops)), times });
            }
            const left = this.diff().length > 0;
            editor.state.frames.forEach((e) => (e.needSave = left));
            if (this.canSave) bsState.vamMessage = 'Task ' + this.taskId + ' · Editing · ' +
                (left ? 'Not everything is saved' : 'Saved at ' + new Date().toLocaleTimeString('en-GB'));
            if (!quiet) editor.showMsg('success', 'Saved');
            return true;
        } catch (e: any) {
            const refused = e instanceof VamError && !e.uncertain;
            if (refused && e.code === 'LEASE_INVALID') this.lease.lose(e);
            else if (refused && e.code !== 'INVALID_LABEL') {
                this.lease.release();
                this.readOnly(`${vamMessage(e)}. Reload the page to see the new version`);
            }
            const again = this.waiting ? '. The save was not confirmed. Click Save to send it again' : '';
            editor.showMsg('error', vamMessage(e) + again);
            return false;
        } finally {
            bsState.saving = false;
        }
    }

    private async send(request: IRequest, seen?: number) {
        const { times, ...body } = request;
        let answer: any;
        try {
            answer = await vam('PATCH', `/tasks/${this.taskId}/annotations`, { ...body, lease_id: this.lease.leaseId });
        } catch (e: any) {
            this.waiting = e.uncertain ? request : undefined;
            throw e;
        }
        this.clock.sent(times);
        // Sent again after the lease was gone. Somebody else may have saved since then.
        if (seen !== undefined && seen !== request.task_rev && seen !== answer.task_rev) {
            this.waiting = undefined;
            throw new VamError(409, 'STALE_REV', 'Somebody else saved after this');
        }
        // Until the new labels are here the save is not over. Sent again, the same request only gives the same answer.
        this.waiting = request;
        await this.loadLabels(answer.task_rev);
        this.waiting = undefined;
    }
    /** Sends a save and puts what the server filled in on the screen, before anybody compares the two. */
    private async push(request: IRequest, seen?: number) {
        const before = this.labels;
        await this.send(request, seen);
        if (this.boxMode === 'interpolate') this.clock.ignore(() => this.refreshComputed(before));
        const ids = new Map(this.labels.map((e) => [e.track, e.id]));
        this.homes = new Map(this.boxes().map((e) => [e.uuid, ids.get(e.userData.trackId) as string]));
    }

    /** How the label of a box was made, undefined for a new one */
    sourceOf(box: Box) {
        return this.labels.find((e) => e.track === box.userData.trackId)?.source;
    }
    /** Number and class of a label of the server, empty when it is gone */
    nameOf(id: string) {
        const label = this.labels.find((e) => e.id === id);
        if (!label) return '';
        const box = this.boxes().find((e) => e.userData.trackId === label.track);
        const name = this.editor.state.classTypes.find((e) => e.label === label.classKey)?.name || label.classKey;
        return `${box ? `#${box.userData.trackName || label.track} ` : ''}${name}`;
    }

    async retake() {
        if (!this.task.permission.can_edit || !this.locked || this.lease.leaseId) return;
        try {
            const result = await this.lease.acquire();
            if (this.waiting) await this.push(this.waiting, result.task_rev);
            else if (result.task_rev !== this.taskRev) {
                await this.lease.release();
                this.readOnly('The data has changed. Your drawing is kept for comparison. Reload to see the new version.');
                return;
            }
            this.locked = false;
            this.editor.setMode(modes.vam);
            this.editor.bsState.vamMessage = 'Task ' + this.taskId + ' · Editing';
        } catch (e) {
            // Without the lease the button to ask for it is there again.
            await this.lease.release();
            this.readOnly(vamMessage(e));
        }
    }

    async close() {
        await this.lease.release();
    }
    readOnly(message: string) {
        this.locked = true;
        this.editor.bsState.vamMessage = `Task ${this.taskId} · View only · ${message}`;
        this.editor.setMode(modes.vamView);
    }
}

function place(box: Box, { center, rotation, size }: IKeyframe, usual: number[]) {
    const [w, x, y, z] = rotation as number[];
    box.position.fromArray(center as number[]);
    box.quaternion.set(x, y, z, w);
    box.scale.fromArray(size || usual);
    box.matrixAutoUpdate = true;
    box.updateMatrixWorld();
}

/** Keeps the server's key frame as it is when the box did not move, so no digit of a tilted box changes. */
function toKeyframe(frame: number, box: Box, size: number[], before?: IKeyframe): IKeyframe {
    if (box.userData.outside) return before?.outside ? before : { frame, occluded: false, outside: true };
    const occluded = !!box.userData.occluded;
    const { x, y, z, w } = box.quaternion.clone().normalize();
    const center = box.position.toArray();
    const scale = box.scale.toArray().slice(0, 3);
    if (before && !before.outside) {
        const old = before.rotation as number[];
        const turn = Math.abs(old[0] * w + old[1] * x + old[2] * y + old[3] * z);
        const near = (a: number[], b: number[]) => a.every((e, i) => Math.abs(e - b[i]) < SAME);
        const sameTurn = 1 - turn < 1e-12;
        if (sameTurn && near(center, before.center as number[]) && near(scale, before.size || size)) {
            return before.occluded === occluded ? before : { ...before, occluded };
        }
        return {
            ...before,
            center,
            rotation: sameTurn ? old : [w, x, y, z],
            ...(before.size || !near(scale, size) ? { size: scale } : {}),
            occluded,
        };
    }
    const own = scale.some((e, i) => Math.abs(e - size[i]) >= SAME);
    return { frame, center, rotation: [w, x, y, z], ...(own ? { size: scale } : {}), occluded, outside: false };
}
