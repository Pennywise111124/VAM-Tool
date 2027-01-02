import * as THREE from 'three';
import { Box } from 'pc-render';
import { IFrame, IUserData } from 'pc-editor';
import type Editor from '../common/Editor';
import type VamSession from './VamSession';
import { Definition, Note, Notes, carried, leave, regroup } from '../../../shared/attributes';
import { LOCKED, Locks } from '../../../shared/locks';
import { textOf } from '../../../shared/settings';
import { FOLLOWING, ONE_FRAME, TrackItem, deletion, keyframeProblem, mergeProblem, outsideProblem, redundant, splitProblem } from '../../../shared/tracks';

interface IItem extends TrackItem {
    box: Box;
    cloud: IFrame;
}
export type IVamTool = 'delete' | 'merge' | 'split' | 'occluded' | 'outside' | 'keyframe';

/**
 * What the buttons of a 3D task do, with the same names as in the image tool.
 * Every method is one step for undo and gives false, with a message, when it did nothing.
 */
export default class VamTools implements Notes {
    private editor: Editor;
    private session: VamSession;
    readonly locks = new Locks();

    constructor(editor: Editor, session: VamSession) {
        this.editor = editor;
        this.session = session;
        let told = 0;
        editor.cmdManager.refuses = (name, data) => {
            if (!this.locks.stops(name, data)) return false;
            // Dragging tries many times.
            if (Date.now() - told > 2000) editor.showMsg('warning', LOCKED);
            told = Date.now();
            return true;
        };
    }
    lock(ids: string[], on?: boolean) {
        this.locks.set(ids, on);
        window.dispatchEvent(new CustomEvent('vam-tools-changed'));
    }
    /** Only these objects are on screen while the results are filtered. Without a list, all are. */
    sift(tracks?: Set<string>) {
        this.editor.pc.annotate3D.userData.listed = tracks;
        this.editor.pc.render();
    }
    private get box(): Box | undefined {
        return this.editor.pc.selection.find((e) => e instanceof Box) as Box | undefined;
    }
    /** The same tools for one box, whether it is selected or not */
    of(box: Box): VamTools {
        return Object.create(this, { box: { value: box } });
    }
    isVeiled(track = '') {
        return !!this.editor.pc.annotate3D.userData.veiled?.has(track);
    }
    /** Hides objects on all frames, or shows them again. Only the screen changes, not the labels. */
    veil(ids: string[], hide = !ids.every((e) => this.isVeiled(e))) {
        const { userData } = this.editor.pc.annotate3D;
        userData.veiled = userData.veiled || new Set<string>();
        ids.forEach((e) => (hide ? userData.veiled.add(e) : userData.veiled.delete(e)));
        this.editor.pc.render();
        window.dispatchEvent(new CustomEvent('vam-tools-changed'));
    }
    private get now() {
        return this.session.numberOf(this.editor.getCurrentFrame());
    }
    private boxesOf(cloud: IFrame) {
        return (this.editor.dataManager.getFrameObject(cloud.id) || []).filter((e) => e instanceof Box) as Box[];
    }
    private items(track?: string): IItem[] {
        if (!track) return [];
        return this.editor.state.frames.flatMap((cloud) =>
            this.boxesOf(cloud)
                .filter((e) => e.userData.trackId === track)
                .map((box) => ({
                    kind: 'box3d',
                    frame: this.session.numberOf(cloud),
                    outside: !!box.userData.outside,
                    computed: !!box.userData.computed,
                    box,
                    cloud,
                })),
        );
    }
    /** Like items, but a computed box that a person moved since the last save counts as drawn. */
    private drawn(track?: string): IItem[] {
        return this.items(track).map((e) => ({ ...e, computed: e.computed && this.session.isComputed(e.box) }));
    }

    /** Frames where a person decided the box of the object */
    keyframes(track = '') {
        return this.items(track).filter((e) => !e.computed).map((e) => e.frame);
    }

    /** All objects of the task, for the choice of what to merge with */
    tracks() {
        const all = new Map<string, { id: string; name: string; className: string; frames: number[]; kinds: string[]; single: boolean; group?: number }>();
        this.editor.state.frames.forEach((cloud) => {
            this.boxesOf(cloud).forEach((box) => {
                const user = this.editor.getObjectUserData(box);
                const id = user.trackId as string;
                const className = this.editor.getClassType(user)?.name || '';
                const info = all.get(id) || { id, name: user.trackName || id, className, frames: [], kinds: ['box3d'], single: !!box.userData.single, group: box.userData.group };
                if (!box.userData.outside) info.frames.push(this.session.numberOf(cloud));
                all.set(id, info);
            });
        });
        return [...all.values()];
    }

    /** Why nothing can be changed now, or an empty text */
    private blocked() {
        const { editor, session } = this;
        if (!session.canSave) return 'You are in view mode';
        if (editor.bsState.saving) return 'Saving';
        return session.unconfirmed ? 'The last save was not confirmed. Save again' : '';
    }
    /** Why a tool cannot be used now, or an empty text. For merge, other is the object that is taken in. */
    problem(tool: IVamTool, other = ''): string {
        const { session, box } = this;
        const blocked = this.blocked();
        if (blocked) return blocked;
        if (!box) return 'Select an object';
        const track = box.userData.trackId;
        if (this.locks.has(track) || this.locks.has(other)) return LOCKED;
        if (box.userData.single && FOLLOWING.includes(tool)) return ONE_FRAME;
        switch (tool) {
            case 'merge':
                if (!other) return '';
                if (other === track) return 'Select two different objects';
                return mergeProblem(this.drawn(track), this.drawn(other));
            case 'split':
                return splitProblem(this.items(track), this.now);
            case 'outside':
                return box.userData.outside ? '' : outsideProblem(this.drawn(track), 'box3d', this.now);
            case 'keyframe':
                return keyframeProblem(this.items(track), 'box3d', this.now);
            case 'occluded':
                return box.userData.outside ? 'The object is outside the scene on this frame' : '';
            default:
                return '';
        }
    }
    private ready(tool: IVamTool, other = '') {
        const problem = this.problem(tool, other);
        if (problem) this.editor.showMsg('warning', problem);
        return !problem;
    }
    private group(step: () => void) {
        this.editor.cmdManager.withGroup(step);
        this.editor.pc.render();
        return true;
    }
    private setData(objects: Box[], data: IUserData) {
        // A computed box remembers where the server put it. Another track, or a save before an undo, would lose that.
        objects.forEach((e) => e.userData.computed && (e.userData.dropped = this.session.origin(e)));
        if (objects.length) this.editor.cmdManager.execute('update-object-user-data', { objects, data });
    }
    private drop(items: IItem[]) {
        if (!items.length) return;
        const data = items.map((e) => ({ objects: [e.box], frame: e.cloud }));
        this.editor.cmdManager.execute('delete-object', data);
    }

    /** What holds for the whole object, for a new box of it */
    about(track: string) {
        const known = this.items(track)[0]?.box.userData;
        return known ? { fixed: { ...known.fixed }, group: known.group } : {};
    }
    note(): Note | undefined {
        const { box } = this;
        if (!box) return undefined;
        const { fixed = {}, values = {}, group } = box.userData;
        return { definitions: this.session.definitions(box), fixed, values, group };
    }
    /** The words on a box, as the settings want them */
    textOf(box: Box) {
        const { trackName, classId, classType } = this.editor.getObjectUserData(box);
        const name = this.editor.getClassType(classId || classType || '')?.name || classType;
        const size = `${box.scale.toArray().map((e) => e.toFixed(1)).join(' × ')} m`;
        return textOf({ id: trackName, name, note: this.of(box).note(), size });
    }
    setAttribute({ key, mutable }: Definition, value: any) {
        if (!this.ready('delete')) return false;
        const field = mutable ? 'values' : 'fixed';
        const items = this.items(this.box!.userData.trackId);
        const chosen = mutable ? carried(items, this.now, (e) => e.box.userData[field]?.[key]) : items;
        return this.group(() => {
            chosen.forEach(({ box }) => this.setData([box], { [field]: { ...box.userData[field], [key]: value } } as any));
            if (mutable) this.setData([this.box as Box], { computed: false } as any);
        });
    }
    neighbours() {
        const track = this.box?.userData.trackId;
        return this.tracks()
            .filter((e) => e.id !== track && e.frames.includes(this.now))
            .map((e) => ({ id: e.id, title: `#${e.name}`, group: e.group }));
    }
    private setGroups(change: Map<string, number | undefined>) {
        if ([...change.keys()].some((e) => this.locks.has(e))) {
            this.editor.showMsg('warning', LOCKED);
            return false;
        }
        return this.group(() =>
            change.forEach((group, track) => this.setData(this.items(track).map((e) => e.box), { group } as any)),
        );
    }
    toggleGroup(id: string) {
        return this.ready('delete') && this.setGroups(regroup(this.tracks(), this.box!.userData.trackId, id));
    }
    leaveGroup() {
        return this.ready('delete') && this.setGroups(leave(this.tracks(), this.box!.userData.trackId));
    }

    /** Deletes the chosen object, or the given ones, on all their frames. A shape has only one. Asks first. */
    async delete(ids = [this.box?.userData.trackId as string]) {
        const named = this.tracks().filter((e) => ids.includes(e.id));
        const chosen = named.filter((e) => !this.locks.has(e.id));
        const count = new Map(chosen.map((e) => [e.id, this.items(e.id).length]));
        let problem = this.blocked() || (chosen.length ? '' : named.length ? LOCKED : 'Select an object');
        if (!problem) {
            try {
                await this.editor.showConfirm(deletion(chosen.map((e) => ({ ...e, frames: count.get(e.id) as number }))));
            } catch {
                return false;
            }
            problem = this.blocked();
        }
        if (problem) {
            this.editor.showMsg('warning', problem);
            return false;
        }
        const items = chosen.flatMap((e) => this.items(e.id));
        this.editor.selectObject();
        return this.group(() => this.drop(items));
    }
    /** Brings the chosen object close in the 3D view */
    zoomTo(object = this.box as Box | undefined) {
        if (!object) return;
        const { x, y, z } = object.scale;
        (this.editor.viewManager.getMainView() as any).focusNear(object.position.clone(), Math.max(9, Math.max(x, y, z) * 4));
    }
    /** Brings a point of the point cloud close */
    lookAt({ x, y, z }: { x: number; y: number; z: number }) {
        (this.editor.viewManager.getMainView() as any).focusNear(new THREE.Vector3(x, y, z), 15);
    }
    /** Takes every box of the object other into the chosen object, which keeps its class. */
    merge(other: string) {
        if (!other || !this.ready('merge', other)) return false;
        const { editor } = this;
        const { trackId, trackName, classId, classType } = editor.getObjectUserData(this.box!);
        const [own, taken] = [this.drawn(trackId), this.drawn(other)];
        const extra = redundant(own, taken);
        const rest = taken.filter((e) => !extra.includes(e));
        const moved = rest.map((e) => e.box);
        const done = this.group(() => {
            this.drop(extra);
            this.setData(moved, { trackId, trackName, classId, classType, ...this.about(trackId as string) } as any);
            this.setData([...own.map((e) => e.box), ...moved], { single: false });
        });
        editor.showMsg('success', 'The two objects were merged');
        return done;
    }
    /** A box of one frame becomes an object that can go on in other frames. */
    follow() {
        if (!this.ready('delete') || !this.box!.userData.single) return false;
        return this.group(() => this.setData([this.box as Box], { single: false }));
    }
    /** The chosen object ends before this frame and goes on as a new object. */
    split() {
        if (!this.ready('split')) return false;
        const { editor, now } = this;
        const { trackId, classId, classType } = editor.getObjectUserData(this.box!);
        const later = this.drawn(trackId).filter((e) => e.frame >= now);
        const fresh = { trackId: editor.createTrackId(), trackName: editor.getId(), classId, classType };
        const done = this.group(() => {
            editor.cmdManager.execute('add-track', { ...fresh });
            this.setData(later.map((e) => e.box), fresh);
            // The new object starts here, so this box has to be a key frame.
            this.setData(later.filter((e) => e.frame === now).map((e) => e.box), { computed: false });
        });
        editor.showMsg('success', `The object was split at frame ${now}`);
        return done;
    }

    /** Hidden behind something on this frame. The box stays. */
    toggleOccluded() {
        if (!this.ready('occluded')) return false;
        const box = this.box as Box;
        return this.group(() => this.setData([box], { occluded: !box.userData.occluded, computed: false }));
    }
    /** A computed box becomes a key frame, a key frame between two others becomes a computed box. */
    toggleKeyframe() {
        if (!this.ready('keyframe')) return false;
        const box = this.box as Box;
        const { computed, occluded, values } = box.userData;
        if (computed) return this.group(() => this.setData([box], { computed: false }));
        const { session } = this;
        const served = () => session.served(box);
        const position = box.position.clone();
        return this.group(() => {
            // The box goes where the server has it computed. Without that nothing moves until a save puts it there.
            // Redo asks again, because a save in between may have brought a new one.
            this.editor.cmdManager.execute('update-transform', {
                object: box,
                get transform() {
                    const shape = served();
                    return shape ? transformOf(shape) : { position };
                },
            });
            this.setData([box], {
                computed: true,
                get occluded() {
                    return (served() || { occluded }).occluded;
                },
                get values() {
                    const shape = served();
                    return shape ? { ...shape.attributes } : values;
                },
                // As the box stands now, so the rounding of a turn does not look like a move.
                get dropped() {
                    return { ...session.shapeOf(box), occluded: !!this.occluded };
                },
            } as any);
        });
    }
    /** Out of the scene on this frame. The box is kept grey until the page is loaded again. */
    toggleOutside() {
        if (!this.ready('outside')) return false;
        const box = this.box as Box;
        const outside = !box.userData.outside;
        return this.group(() => this.setData([box], { outside, computed: false, ...(outside ? { occluded: false } : {}) }));
    }
}

/** A box of the server as the command that moves a box takes it */
function transformOf({ center, rotation, size }: NonNullable<ReturnType<VamSession['served']>>) {
    const [w, x, y, z] = rotation as number[];
    return {
        position: new THREE.Vector3().fromArray(center as number[]),
        rotation: new THREE.Euler().setFromQuaternion(new THREE.Quaternion(x, y, z, w)),
        scale: new THREE.Vector3().fromArray(size as number[]),
    };
}
