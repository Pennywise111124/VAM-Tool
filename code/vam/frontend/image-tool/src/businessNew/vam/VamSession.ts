import {
  AnnotateModeEnum,
  AnnotateObject,
  Event,
  IClassType,
  IDataResource,
  IFrame,
  MsgType,
  SourceType,
  StatusType,
  ToolType,
} from 'image-editor';
import { Cuboid, Ellipse, Line, Points, Polygon, Rect, Tag } from 'image-editor';
import { ShapeRoot } from 'image-editor/ImageView';
import { readLabels, startAtIssue } from '../../../../shared/work';
import { Source, afterEdit } from '../../../../shared/results';
import { v4 as uuid } from 'uuid';
import type Editor from '../common/Editor';
import pageModes from '../configs/mode';
import VamMasks, { IMaskChange } from './VamMasks';
import VamTools from './VamTools';
import { IMAGE_KINDS, ImageKind, Keyframe, kindOf, measure, nearest, toAttrs, toKeyframe } from '../../../../shared/shapes';
import { Definition, Values, fill, noted, same } from '../../../../shared/attributes';
import { uncovered } from '../../../../shared/tracks';
import { startAutosave } from '../../../../shared/autosave';
import { WorkClock } from '../../../../shared/worktime';
import { VamError, VamLease, vam, vamFile, vamMessage } from '../../../../shared/vam';

const TAG_COLORS = ['#57ccef', '#b39ddb', '#ffcc80', '#a5d6a7', '#ef9a9a'];
const COLORS: Record<string, string> = {
  vehicle: '#ffb300',
  pedestrian: '#e91e63',
  cyclist: '#00bcd4',
  sign: '#8bc34a',
};
const SHAPES: Record<ImageKind, new (config?: any) => AnnotateObject> = {
  box2d: Rect,
  polygon2d: Polygon,
  polyline2d: Line,
  points2d: Points,
  ellipse2d: Ellipse,
  cuboid2d: Cuboid,
  tag2d: Tag,
};

/** One kind of shape of a track, as the server has it */
interface ILabel {
  id: string;
  rev: number;
  kind: ImageKind;
  source: Source;
  /** Name of the track on the server, empty for a shape of one frame */
  track: string;
  classKey: string;
  keyframes: Map<number, Keyframe>;
  /** Boxes the server worked out between two key frames. They are shown and never saved as they are. */
  computed: Map<number, Keyframe>;
  excluded: Set<number>;
  /** Attributes that are the same on every frame */
  attributes: Values;
  group?: number;
}
interface IChange {
  ops: any[];
  /** What the server will have when it accepts ops, still with the revisions of today */
  after: Map<string, ILabel>;
  /** Label id to track of the editor, for new labels */
  created: Map<string, string>;
  deletedTracks: number;
  restored: number[];
  masks?: IMaskChange;
  /** Label of every shape once this is saved */
  homes: Map<string, string>;
}
interface IRequest {
  clientOp: string;
  taskRev: number;
  change: IChange;
  /** Working time that the request carries */
  times: Map<any, number>;
}

/** Everything the image tool does differently when it is opened with vamTaskId. */
export default class VamSession {
  editor: Editor;
  taskId: string;
  task: any;
  lease: VamLease;
  taskRev = 0;
  maskInProgress = false;
  /** The boxes between the key frames are older than the last save */
  private behind = false;
  attachTrack = '';
  answering = false;
  camera = '';
  /** 'interpolate' when the server fills in boxes, empty for masks */
  boxMode = '';
  /** New shapes are for one frame only, instead of an object that goes on */
  single = false;
  labels: Map<string, ILabel> = new Map();
  masks: VamMasks;
  tools: VamTools;
  /** A request without an answer. It is sent again as it was, before anything new. */
  waiting?: IRequest;
  /** Track of the editor for each label, a new track keeps its own name until the page is loaded again */
  private trackOfLabel: Map<string, string> = new Map();
  /** Short numbers to show, the server's names are too long to read on a picture */
  private numbers: Map<string, string> = new Map();
  /** Class and camera of the labels on the other cameras, which are not loaded */
  private elsewhere: Map<string, string[]> = new Map();
  /** Label that each shape was in at the last save. A shape that was read keeps the label in its own id. */
  private homes: Map<string, string> = new Map();
  /** Working time of each shape of a track, or of each mask */
  private clock: WorkClock<any> = new WorkClock<any>(() => this.state.editing && !this.answering && !this.waits);

  constructor(editor: Editor, taskId: string) {
    this.editor = editor;
    this.taskId = taskId;
    this.masks = new VamMasks(taskId, this.clock);
    this.tools = new VamTools(editor, this);
    this.lease = new VamLease(taskId, (error) => this.readOnly(vamMessage(error), true));
  }
  get state() {
    return this.editor.bsState.vam!;
  }
  /** Masks cannot be changed while a save is on its way. Boxes can, and that work goes into the next save. */
  private get waits() {
    return this.state.kind === 'mask2d' && (this.editor.bsState.doing.saving || this.state.unconfirmed);
  }
  /** A task with shapes on the image, a box or any other kind. Masks are not shapes. */
  get isBox() {
    return this.task.kind === 'box2d';
  }

  async open() {
    const { editor, state } = this;
    this.task = await vam('GET', `/tasks/${this.taskId}`);
    const { task } = this;
    if (!['box2d', 'mask2d'].includes(task.kind)) {
      throw new Error('This task cannot be opened in the image editor');
    }
    state.kind = task.kind;

    await startAtIssue(task,editor.bsState.query);
    const frames = this.createFrames();
    await this.loadClasses(frames[0].datasetId as string);

    if (task.permission.can_edit) {
      try {
        await this.lease.acquire();
      } catch (e: any) {
        if (!(e instanceof VamError) || e.uncertain) throw e;
        this.readOnly(vamMessage(e), true);
      }
    } else {
      this.readOnly(
        task.lease_owner_name ? `${task.lease_owner_name} is editing` : 'You can view this task but not edit it',
        false,
      );
    }
    // The labels are read after the lease, so nobody can change them in between.
    await this.loadLabels();

    editor.state.isSeriesFrame = true;
    editor.dataManager.setSceneDataByFrames(frames);
    editor.state.sceneIds = [frames[0].sceneId as string];
  }
  /** Lets the person draw, once the first frame is there. Its arrival clears a shape that is being drawn. */
  begin() {
    const load = this.editor.loadFrame.bind(this.editor);
    this.editor.loadFrame = async (index, ...rest) => {
      if (index !== this.editor.state.frameIndex) await this.fill();
      await load(index, ...rest);
    };
    if (this.lease.leaseId) this.editable();
    this.autosave();
    const touch = (objects: any[]) => this.clock.touch(...objects.map((e) => () => this.timeKey(kindOf(e.className), e.userData.trackId)));
    [Event.ANNOTATE_ADD, Event.ANNOTATE_CHANGE, Event.ANNOTATE_REMOVE].forEach((e) => this.editor.on(e, touch));
    this.clock.start();
  }
  private timeKey(kind?: ImageKind, trackId?: string) {
    return kind && trackId ? `${kind}|${trackId}` : undefined;
  }
  private timeKeyOf({ op, id, kind }: any, { created }: IChange) {
    return op === 'create' ? this.timeKey(kind, created.get(id)) : this.timeKey(this.labels.get(id)?.kind, this.trackOfLabel.get(id));
  }

  private createFrames(): IFrame[] {
    const { task, editor } = this;
    const images: any[] = [];
    task.frames.forEach((frame: any) => {
      frame.assets
        .filter((e: any) => e.asset_key === 'image')
        .forEach((asset: any) => images.push({ ...asset, vamFrame: frame.frame }));
    });
    const cameras = [...new Set(images.map((e) => e.sensor_key))];
    const wanted = editor.bsState.query.camera;
    if (wanted && !cameras.includes(wanted)) throw new Error(`The task has no camera ${wanted}`);
    this.camera = wanted || (cameras.includes('FRONT') ? 'FRONT' : cameras[0]);
    const frames = images
      .filter((e) => e.sensor_key === this.camera)
      .map(
        (e) =>
          ({
            id: String(e.data_id),
            datasetId: String(e.dataset_id),
            sceneId: `vam-${this.taskId}`,
            loadState: '',
            needSave: false,
            classifications: [],
            vamFrame: e.vamFrame,
            vamFile: e,
          } as IFrame),
      );
    if (frames.length === 0) throw new Error('The task has no images');
    return frames;
  }

  private async loadClasses(datasetId: string) {
    const { project_id, class_version, kind } = this.task;
    const query = `class_version=${encodeURIComponent(class_version)}`;
    const { classes, tags } = await vam('GET', `/projects/${project_id}/classes?${query}`);
    const types: IClassType[] = [];
    classes.forEach((e: any) => {
      const mapping = e.mappings.find((m: any) => String(m.dataset_id) === datasetId);
      const usable = this.isBox ? e.kinds.some((k: string) => k in IMAGE_KINDS) : e.kinds.includes(kind);
      if (!usable || !mapping) return;
      types.push({
        id: String(mapping.class_id),
        name: e.name,
        label: e.key,
        color: COLORS[e.key] || '#b39ddb',
        attrs: [],
        kinds: e.kinds,
        attributes: e.attributes || [],
        toolType: this.isBox ? ToolType.BOUNDING_BOX : ToolType.POLYGON,
        toolTypeOptions: {},
      } as any);
    });
    const objects = types.length;
    // Tags belong to the project, not to the dataset, and are never offered for shapes.
    if (this.isBox) {
      (tags || []).forEach((e: any, n: number) =>
        types.push({
          id: `tag:${e.key}`, name: e.name, label: e.key, color: TAG_COLORS[n % TAG_COLORS.length], attrs: [], kinds: ['tag2d'],
          attributes: e.attributes || [], tag: true, active: e.active, toolType: ToolType.BOUNDING_BOX, toolTypeOptions: {},
        } as any),
      );
    }
    if (objects === 0) throw new Error('The classes of this task are not matched to the dataset');
    this.editor.setClassTypes(types);
    if (objects === 1) this.editor.state.currentClass = types[0].id;
  }

  /** Read again after a save, the labels must still be the ones of that save, or somebody else's work would be taken for ours. */
  private async loadLabels(again = false) {
    const answer = await readLabels(this);
    if (again && answer.task_rev !== this.taskRev) {
      this.behind = this.state.unconfirmed = false;
      throw new VamError(409, 'STALE_REV', 'Somebody else saved after this');
    }
    this.boxMode = answer.box_mode || '';
    this.taskRev = answer.task_rev;
    window.dispatchEvent(new CustomEvent('vam-labels-loaded'));
    this.state.taskRev = answer.task_rev;
    this.labels.clear();
    const labels = answer.labels.filter((e: any) => e.data.camera === this.camera);
    this.elsewhere = new Map(answer.labels.filter((e: any) => !labels.includes(e)).map((e: any) => [e.id, [e.class, e.data.camera]]));
    if (!this.isBox) return this.masks.load(labels);
    labels.forEach((e: any) => {
      this.labels.set(e.id, {
        id: e.id,
        rev: e.rev,
        kind: e.kind,
        source: e.source,
        track: e.track || '',
        classKey: e.class,
        keyframes: new Map(e.data.keyframes.map((k: Keyframe) => [k.frame, k])),
        computed: new Map((e.interpolated || []).map((k: Keyframe) => [k.frame, k])),
        excluded: new Set(e.data.excluded_frames),
        attributes: e.data.attributes || {},
        group: e.data.group,
      });
      if (!this.trackOfLabel.has(e.id)) this.trackOfLabel.set(e.id, e.track || e.id);
      const track = this.trackOfLabel.get(e.id) as string;
      if (!this.numbers.has(track)) this.numbers.set(track, `${this.numbers.size + 1}`);
    });
  }
  /** Attributes that the project declared for a class */
  definitions(classId = ''): Definition[] {
    return (this.editor.getClassType(classId) as any)?.attributes || [];
  }
  /** The label of a shape, undefined for a new one */
  labelId(object: any) {
    return this.labelOf(object.userData.trackId, kindOf(object.className))?.id;
  }
  /** How the label of a shape was made, undefined for a new one */
  sourceOf(object: any) {
    return this.labelOf(object.userData.trackId, kindOf(object.className))?.source;
  }
  /** Number and class of a label of the server, empty when it is gone */
  nameOf(id: string) {
    const label = this.isBox ? this.labels.get(id) : this.masks.list.find((e) => e.id === id);
    const className = (key: string) => this.editor.state.classTypes.find((e) => e.label === key)?.name || key;
    const other = this.elsewhere.get(id);
    if (other) return `${className(other[0])} on ${other[1]}`;
    if (!label) return '';
    const number = this.isBox
      ? this.numbers.get(this.trackOfLabel.get(id) as string)
      : this.masks.list.filter((e) => e.frame === (label as any).frame).findIndex((e) => e.id === id) + 1;
    return `#${number} ${className(label.classKey)}`;
  }
  private labelOf(trackId: string, kind?: ImageKind) {
    return [...this.labels.values()].find((e) => e.kind === kind && this.trackOfLabel.get(e.id) === trackId);
  }

  loadFrames(frames: IFrame[]) {
    const { editor } = this;
    editor.clearResource({ resetBgRotation: true });
    const fresh = frames.filter((frame) => !editor.dataManager.getFrameObject(frame.id));
    if (fresh.length === 0) return;
    fresh.forEach((frame) => {
      const root = new ShapeRoot({ frame, type: AnnotateModeEnum.INSTANCE });
      editor.dataManager.setFrameRoot(frame.id, [root]);
      const objects: AnnotateObject[] = [];
      this.labels.forEach((label) => {
        const keyframe = label.keyframes.get(frame.vamFrame) || label.computed.get(frame.vamFrame);
        if (keyframe) objects.push(this.createShape(label, keyframe));
      });
      editor.mainView.updateObjectByUserData(objects);
      root.addObjects(objects);
    });
    editor.emit(
      Event.ANNOTATIONS_LOADED,
      fresh.map((e) => e.id),
    );
  }
  private createShape(label: ILabel, keyframe: Keyframe) {
    const { frame, occluded, outside } = keyframe;
    // A frame out of the scene has no shape. The closest one is shown faintly, so it can be brought back.
    const source = outside ? nearest([...label.keyframes.values()], frame) : keyframe;
    const shape = new SHAPES[label.kind](toAttrs(label.kind, source || keyframe));
    const classType = this.editor.state.classTypes.find((e) => e.label === label.classKey);
    const trackId = this.trackOfLabel.get(label.id);
    shape.uuid = `${label.id}@${frame}`;
    shape.userData = {
      classId: classType?.id || '',
      classType: classType?.name || '',
      attrs: {},
      trackId,
      trackName: this.numbers.get(trackId as string) || trackId,
      sourceId: this.editor.state.defaultSourceId,
      sourceType: SourceType.DATA_FLOW,
      occluded,
      outside,
      computed: !label.keyframes.has(frame),
      single: !label.track,
      fixed: { ...label.attributes },
      values: { ...keyframe.attributes },
      z: keyframe.z || 0,
      group: label.group,
    } as any;
    return shape;
  }
  /** The shape the server worked out for this frame, if it has one */
  served(object: any): Keyframe | undefined {
    return this.labelOf(object.userData.trackId, kindOf(object.className))?.computed.get(object.frame?.vamFrame);
  }
  /** What a computed shape is compared with: as it was when it stopped being a key frame, or as the server worked it out */
  origin(object: any): Keyframe | undefined {
    return object.userData.dropped || this.served(object);
  }
  /** True when nobody moved the box after the server worked it out or after it stopped being a key frame */
  isComputed(object: any) {
    if (!object.userData.computed) return false;
    const origin = this.origin(object);
    return !origin || this.toKeyframe(object, kindOf(object.className) as ImageKind, object.frame, origin) === origin;
  }
  /** After a save the boxes between the key frames are new, and some of them may have become key frames. */
  private async refreshComputed() {
    const { editor } = this;
    const { dataManager } = editor;
    const before = new Map(this.labels);
    await this.loadLabels(true);
    let steps = 0;
    const changed: AnnotateObject[] = [];
    const gone: { object: AnnotateObject; frame: IFrame }[] = [];
    const fresh: { object: AnnotateObject; frame: IFrame }[] = [];
    editor.state.frames.forEach((frame) => {
      const objects = (dataManager.getFrameObject(frame.id) || []) as any[];
      this.labels.forEach((label) => {
        if (label.kind === 'tag2d') return;
        const now = frame.vamFrame;
        const [keyframe, computed] = [label.keyframes.get(now), label.computed.get(now)];
        const trackId = this.trackOfLabel.get(label.id);
        const object = objects.find((e) => e.userData.trackId === trackId && kindOf(e.className) === label.kind);
        if (!object) {
          if (keyframe || computed) fresh.push({ object: this.createShape(label, (keyframe || computed) as Keyframe), frame });
          return;
        }
        if (!object.userData.computed) return;
        const { dropped } = object.userData;
        const old = dropped || before.get(label.id)?.computed.get(now);
        const moved = !!old && this.toKeyframe(object, label.kind, frame, old) !== old;
        // It stopped being a key frame while the save was on its way, and the next save tells the server.
        if (keyframe && dropped && !moved) return;
        if (keyframe) object.userData.computed = false;
        // Somebody may have moved it while the save was on its way.
        else if (moved) return;
        else if (computed) {
          object.setAttrs(toAttrs(label.kind, computed));
          Object.assign(object.userData, { occluded: computed.occluded, values: { ...computed.attributes }, z: computed.z || 0 });
          delete object.userData.dropped;
        } else {
          gone.push({ object, frame });
          return;
        }
        changed.push(object);
      });
    });
    this.clock.ignore(() => {
      gone.forEach(({ object, frame }) => dataManager.removeAnnotates(object, frame));
      fresh.forEach(({ object, frame }) => dataManager.addAnnotates(object, frame));
    });
    steps = gone.length + fresh.length;
    editor.mainView.updateObjectByUserData([...changed, ...fresh.map((e) => e.object)]);
    editor.mainView.updateToolStyleByClass();
    // The earlier steps speak of boxes that are not there any more.
    if (steps) editor.cmdManager.reset();
    window.dispatchEvent(new CustomEvent('vam-refresh'));
  }

  async loadImage(frame: IFrame): Promise<IDataResource> {
    const { file_key, name, size } = frame.vamFile;
    const path = `/sequences/${this.task.sequence_id}/files/${encodeURIComponent(file_key)}`;
    let url: string;
    try {
      url = URL.createObjectURL(await vamFile(path));
    } catch (e: any) {
      this.editor.showMsg(MsgType.error, `Frame ${frame.vamFrame}: ${vamMessage(e)}`);
      throw e;
    }
    // The picture is decoded right after this returns and the address is not used again.
    setTimeout(() => URL.revokeObjectURL(url), 60 * 1000);
    return { url, name, size, deviceName: this.camera, time: Date.now() };
  }

  /** Compares the drawing with the server's labels, one operation for each frame that differs. */
  private diff(): IChange {
    const { editor } = this;
    const change: IChange = { ops: [], after: new Map(), created: new Map(), deletedTracks: 0, restored: [], homes: new Map() };
    interface IDrawn {
      kind: ImageKind;
      trackId: string;
      single: boolean;
      classKey: string;
      definitions: Definition[];
      fixed: Values;
      group?: number;
      label?: ILabel;
      /** Only what a person decided. Computed boxes are in present. */
      frames: Map<number, Keyframe>;
      present: Set<number>;
      removed: number[];
      shapes: string[];
    }
    const drawn = new Map<string, IDrawn>();
    /** Labels with a shape that went to another track. Their end is a merge and not a loss. */
    const moved = new Set<string>();
    editor.state.frames.forEach((frame) => {
      const objects = editor.dataManager.getFrameObject(frame.id) || [];
      objects.forEach((object: any) => {
        const kind = kindOf(object.className);
        if (!kind) throw new Error(`Frame ${frame.vamFrame} has a shape that VAM cannot save`);
        const { trackId, classId } = editor.getUserData(object);
        const name = IMAGE_KINDS[kind].name;
        const type: any = editor.getClassType(classId || '');
        if (!type?.label) throw new Error(`Choose a class for the ${name.toLowerCase()} on frame ${frame.vamFrame}`);
        if (!type.kinds.includes(kind)) throw new Error(`Class ${type.name} does not use the ${name.toLowerCase()} shape`);
        const key = `${kind}|${trackId}`;
        let track = drawn.get(key);
        if (!track) {
          track = { kind, trackId, single: !!object.userData.single, classKey: type.label, definitions: type.attributes, fixed: object.userData.fixed || {}, group: object.userData.group, label: this.labelOf(trackId, kind), frames: new Map(), present: new Set(), removed: [], shapes: [] };
          drawn.set(key, track);
        }
        const now = frame.vamFrame;
        if (track.present.has(now)) {
          throw new Error(`An object has two ${name.toLowerCase()} shapes on frame ${frame.vamFrame}. Delete one of them`);
        }
        const origin = this.homes.get(object.uuid) || object.uuid.split('@')[0];
        if (origin !== track.label?.id) moved.add(origin);
        track.shapes.push(object.uuid);
        track.present.add(now);
        const before = track.label?.keyframes.get(now);
        const computed = track.label?.computed.get(now);
        if (!object.userData.computed) {
          const keyframe = this.toKeyframe(object, kind, frame, before || computed);
          track.frames.set(now, keyframe);
        } else if (!this.isComputed(object)) track.frames.set(now, this.toKeyframe(object, kind, frame, before || computed));
        else if (before) track.removed.push(now);
      });
    });

    // Shapes of one object share the name of its track.
    const names = new Map<string, string>();
    this.labels.forEach((e) => e.track && names.set(this.trackOfLabel.get(e.id) as string, e.track));
    const nameOf = (trackId: string, classKey: string, id: string) => {
      if (!names.has(trackId)) names.set(trackId, `${classKey}-${id.slice(0, 8)}`);
      return names.get(trackId) as string;
    };
    drawn.forEach(({ kind, trackId, single, classKey, definitions, fixed, group, label, frames, present, removed, shapes }) => {
      const kept = [...present].some((e) => !frames.has(e) && !removed.includes(e) && label?.computed.has(e));
      if (!kept && [...frames.values()].every((e) => e.outside)) {
        throw new Error(`Object ${names.get(trackId) || '(new)'} needs at least one frame in the scene`);
      }
      const attributes = fill(definitions, fixed, false);
      const about = { ...(Object.keys(attributes).length ? { attributes } : {}), ...(group ? { group } : {}) };
      if (!label) {
        const id = uuid();
        const track = single ? '' : nameOf(trackId, classKey, id);
        change.ops.push({
          op: 'create',
          base_rev: 0,
          id,
          kind,
          class: classKey,
          ...(track ? { track } : {}),
          source: 'manual',
          data: { camera: this.camera, ...about, excluded_frames: [], keyframes: [...frames.values()] },
        });
        change.after.set(id, { id, rev: 0, kind, source: 'manual', track, classKey, keyframes: frames, computed: new Map(), excluded: new Set(), attributes, group });
        change.created.set(id, trackId);
        shapes.forEach((e) => change.homes.set(e, id));
        return;
      }
      shapes.forEach((e) => change.homes.set(e, label.id));
      const base = { id: label.id, base_rev: label.rev };
      const keyframes = new Map(label.keyframes);
      const excluded = new Set(label.excluded);
      const ops: any[] = [];
      // Frames in the scene go first and lost frames last, so the track never runs out of shapes on the way.
      const changed = [...frames.values()].filter((e) => e !== label.keyframes.get(e.frame));
      changed.sort((a, b) => Number(a.outside) - Number(b.outside));
      changed.forEach((keyframe) => {
        const { frame } = keyframe;
        const restore = excluded.delete(frame);
        if (restore) change.restored.push(frame);
        ops.push({ op: restore ? 'restore_frame' : 'update', ...base, data: { keyframes: [keyframe] } });
        keyframes.set(frame, keyframe);
      });
      const isSame = same(definitions, label.attributes, fixed, false);
      if (!isSame || label.group !== group) {
        ops.unshift({ op: 'update', ...base, data: { ...(isSame ? {} : { attributes }), group: group || null } });
      }
      if (classKey !== label.classKey) ops.unshift({ op: 'update', ...base, class: classKey });
      const track = label.track || (single ? '' : nameOf(trackId, classKey, label.id));
      // Other frames can only be added once the shape is an object that goes on.
      if (track !== label.track) ops.unshift({ op: 'update', ...base, track });
      removed.forEach((frame) => {
        ops.push({ op: 'remove_keyframe', frame, ...base });
        keyframes.delete(frame);
      });
      const all = this.boxMode === 'interpolate' ? editor.state.frames.map((e) => e.vamFrame) : [];
      [...label.keyframes.keys(), ...label.computed.keys()].forEach((frame) => {
        if (present.has(frame)) return;
        const own = [...label.keyframes.values()];
        [frame, ...uncovered(own, [...frames.values()], frame, all).filter((e) => !label.excluded.has(e))].forEach((e) => {
          ops.push({ op: 'delete', scope: 'frame', frame: e, ...base });
          keyframes.delete(e);
          excluded.add(e);
        });
      });
      change.ops.push(...ops);
      change.after.set(label.id, { ...label, track, classKey, keyframes, excluded, group, attributes: isSame ? label.attributes : attributes });
    });
    this.labels.forEach((label) => {
      if (change.after.has(label.id)) return;
      change.ops.push({ op: 'delete', scope: 'track', id: label.id, base_rev: label.rev });
      if (!moved.has(label.id)) change.deletedTracks++;
    });
    return change;
  }

  /** The shape in pixels of the image, as it is drawn */
  geometry(object: AnnotateObject) {
    return measure(kindOf(object.className) as ImageKind, object.attrs as any);
  }
  private toKeyframe(object: AnnotateObject, kind: ImageKind, frame: IFrame, before?: Keyframe): Keyframe {
    const info = frame.vamFile.info || {};
    const image = frame.imageData?.image;
    const size = {
      width: info.width || image?.naturalWidth || Infinity,
      height: info.height || image?.naturalHeight || Infinity,
    };
    try {
      const shape = toKeyframe(kind, object.attrs as any, object.userData, frame.vamFrame, size, before);
      const data = object.userData as any;
      // A computed box takes its values from the key frame before it, so only another place makes it a key frame.
      if (data.computed && shape === before) return shape;
      return noted(this.definitions(data.classId), shape, before, data, kind !== 'tag2d');
    } catch (e: any) {
      throw new Error(`${IMAGE_KINDS[kind].name} on frame ${frame.vamFrame} ${e.message}`);
    }
  }

  /**
   * Saves before another frame opens, so a new or changed track is already there.
   * A save that needs an answer from the person waits for the Save button.
   */
  private async fill() {
    if (!this.state.editing || this.waiting || !this.editor.needSave() || this.maskInProgress) return;
    if (this.isBox && this.boxMode !== 'interpolate') return;
    if (!this.held()) await this.save(true);
  }
  /** Why only the person can save this, or an empty text */
  private held(): string {
    if (this.waiting) return 'The last save was not confirmed. Click Save to send it again';
    const ask = 'Not saved automatically. Click Save to confirm what was deleted';
    if (!this.isBox) return this.masks.hasErased ? ask : '';
    try {
      const { deletedTracks, restored } = this.diff();
      return deletedTracks || restored.length ? ask : '';
    } catch (e: any) {
      return `Not saved automatically. ${vamMessage(e)}`;
    }
  }
  private autosave() {
    const { editor, state } = this;
    startAutosave({
      changed: () => state.editing && editor.needSave(),
      busy: () =>
        editor.bsState.doing.saving || this.answering || this.maskInProgress || editor.state.status !== StatusType.Default ||
        !!editor.mainView.currentDrawTool?.doing(),
      held: () => this.held(),
      save: () => this.save(true),
      tell: (message) => editor.showMsg(MsgType.warning, message),
    });
  }

  async save(quiet = false): Promise<boolean> {
    const { editor, state } = this;
    if (editor.bsState.doing.saving || this.answering) return false;
    if (this.maskInProgress) {
      editor.showMsg(MsgType.warning, 'Finish the stroke or close the polygon before you save');
      return false;
    }
    if (!this.lease.leaseId) {
      editor.showMsg(MsgType.warning, 'You are in view mode, so nothing was saved');
      return false;
    }
    if (!this.isBox) this.clock.rest();
    editor.bsState.doing.saving = true;
    try {
      if (this.waiting) await this.push(this.waiting);
      else await this.catchUp();
      const change = this.isBox ? this.diff() : await this.maskChange();
      if (change.ops.length > 0) {
        if (!(await this.confirm(change))) return false;
        const times = change.masks ? change.masks.times : this.clock.note(change.ops, (op) => this.timeKeyOf(op, change));
        await this.push({ clientOp: uuid(), taskRev: this.taskRev, change, times });
      }
      this.markFrames();
      state.savedAt = new Date().toLocaleTimeString('en-GB');
      if (editor.needSave()) editor.showMsg(MsgType.warning, 'Some changes are not saved yet');
      else if (!quiet) editor.showMsg(MsgType.success, 'Saved');
      editor.emit(Event.SAVE_SUCCESS);
      return true;
    } catch (e: any) {
      this.onSaveError(e);
      return false;
    } finally {
      editor.bsState.doing.saving = false;
    }
  }

  definitionsOf(classKey: string): Definition[] {
    return (this.editor.state.classTypes.find((e) => e.label === classKey) as any)?.attributes || [];
  }
  private async maskChange(): Promise<IChange> {
    const masks = await this.masks.change(this.camera, this.lease.leaseId, (key) => this.definitionsOf(key));
    return { ops: masks.ops, after: new Map(), created: new Map(), deletedTracks: 0, restored: [], homes: new Map(), masks };
  }

  private async confirm({ deletedTracks, restored }: IChange) {
    const notes: string[] = [];
    if (deletedTracks > 0) notes.push(`${deletedTracks} object(s) will be deleted on every frame of the task.`);
    if (restored.length > 0) notes.push(`Deleted shapes are drawn again on frames ${restored.join(', ')}.`);
    if (notes.length === 0) return true;
    return this.editor
      .showConfirm({
        title: 'Confirm before saving',
        subTitle: notes.join(' '),
        okText: 'Save',
        cancelText: 'Back',
        okDanger: deletedTracks > 0,
      })
      .then(
        () => true,
        () => false,
      );
  }

  /** Sends a save and reads what the server filled in. A read that fails is done again with the next save. */
  private async push(request: IRequest, seen?: number) {
    await this.send(request, seen);
    this.behind = this.boxMode === 'interpolate';
    // Until then the screen differs from the server, so what is missing there was not deleted by the person.
    this.state.unconfirmed = this.behind;
    await this.catchUp();
  }
  private async catchUp() {
    if (!this.behind) return;
    await this.refreshComputed();
    this.behind = false;
    this.state.unconfirmed = false;
  }
  /** With seen, the revision of the task before a save is sent again, it finds out if somebody else saved after it. */
  private async send(request: IRequest, seen?: number) {
    const { clientOp, taskRev, change } = request;
    let answer: any;
    try {
      answer = await vam('PATCH', `/tasks/${this.taskId}/annotations`, {
        client_op: clientOp,
        lease_id: this.lease.leaseId,
        task_rev: taskRev,
        ops: change.ops,
      });
    } catch (e: any) {
      this.waiting = e.uncertain ? request : undefined;
      this.state.unconfirmed = !!this.waiting;
      throw e;
    }
    this.waiting = undefined;
    this.state.unconfirmed = false;
    this.clock.sent(request.times);
    if (seen !== undefined && seen !== taskRev && seen !== answer.task_rev) throw new VamError(409, 'STALE_REV', 'Somebody else saved after this');
    this.taskRev = this.state.taskRev = answer.task_rev;
    if (change.masks) {
      this.masks.saved(change.masks, new Map(answer.changed.map((e: any) => [e.id, e.rev])));
      return;
    }
    answer.changed.forEach((e: any) => {
      const label = change.after.get(e.id);
      if (!label) return;
      label.rev = e.rev;
      label.source = afterEdit(label.source);
    });
    change.created.forEach((trackId, labelId) => this.trackOfLabel.set(labelId, trackId));
    this.labels = change.after;
    this.homes = change.homes;
  }

  /** Only frames that still differ keep the mark, because drawing may go on during a save. */
  markFrames() {
    const { editor } = this;
    if (!this.isBox) {
      const { frames } = this.masks;
      editor.state.frames.forEach((e) => (e.needSave = frames.has(e.vamFrame)));
      return;
    }
    let left = new Set<number>();
    try {
      this.diff().ops.forEach((op) => {
        const frames = op.data?.keyframes?.map((e: Keyframe) => e.frame) || [op.frame];
        frames.forEach((e: number) => left.add(e));
      });
    } catch (e) {
      left = new Set(editor.state.frames.map((e) => e.vamFrame));
    }
    const all = left.has(undefined as any);
    editor.state.frames.forEach((frame) => {
      frame.needSave = all || left.has(frame.vamFrame);
    });
  }

  private onSaveError(error: any) {
    const { editor, state } = this;
    if (error instanceof VamError && !error.uncertain) {
      if (error.code === 'LEASE_INVALID' || error.status === 423) this.lease.lose(error);
      else if ([401,403].includes(error.status) || ['STALE_REV', 'TASK_ACCEPTED', 'FORBIDDEN', 'INVALID_STATE'].includes(error.code)) {
        this.lease.release();
        this.readOnly(vamMessage(error), false);
        state.stale = true;
      }
    }
    const lost = state.unconfirmed ? '. The save was not confirmed. Click Save to send it again' : '';
    editor.showMsg(MsgType.error, vamMessage(error) + lost);
  }

  /** Asks for the lease again and goes on with the drawing when nobody changed the labels meanwhile. */
  async retake() {
    const { editor, state } = this;
    if (state.asking) return;
    state.asking = true;
    try {
      const { task_rev } = await this.lease.acquire();
      if (this.waiting) await this.push(this.waiting, task_rev);
      else if (task_rev !== this.taskRev) {
        if (editor.needSave() || this.maskInProgress) {
          await this.lease.release();
          this.readOnly('The labels were changed somewhere else after you loaded them', false);
          state.stale = true;
          return;
        }
        window.location.reload();
        return;
      }
      this.editable();
      editor.showMsg(MsgType.success, 'You can edit now');
    } catch (e: any) {
      if (this.lease.leaseId) this.onSaveError(e);
      else state.message = vamMessage(e);
      if (!state.editing) await this.lease.release();
    } finally {
      state.asking = false;
    }
  }

  private editable() {
    Object.assign(this.state, { editing: true, message: '', canRetake: false, stale: false });
    this.editor.setMode(this.isBox ? pageModes.vamBox : pageModes.vamMask);
  }
  readOnly(message: string, canRetake: boolean) {
    Object.assign(this.state, { editing: false, message, canRetake });
    this.editor.setMode(pageModes.vamView);
  }
}
