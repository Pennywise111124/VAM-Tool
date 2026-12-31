import type Editor from '../common/Editor';
import type VamSession from './VamSession';
import { viewOnly } from '../../../shared/work';
import VamPoints from './points';
import VamMap from './map';

/**
 * Labels of a LiDAR task that are not boxes. VamSession keeps the lock, the revision, client_op and sending again after a
 * lost answer. A part shows its labels and says what changed.
 */
export interface VamPart {
    /** False while labels of this kind cannot be drawn. The task then opens to look at. */
    readonly ready: boolean;
    /** Labels as the server has them, when the task opens and after each save */
    load(labels: any[]): void | Promise<void>;
    /**
     * The operations of a save, empty when nothing changed. It is asked again after a save, to see whether anything is left.
     * Set needSave on the frame when something is drawn, that is what the editor asks before the page closes.
     */
    diff(): any[];
    /** Uploads the files these operations need and gives the fields to send with them, such as point_files */
    files?(ops: any[]): Promise<Record<string, any>>;
}

export function partOf(session: VamSession, editor: Editor): VamPart | undefined {
    const { kind } = session.task;
    const ready = !viewOnly.includes(kind);
    if (kind === 'points3d') return new VamPoints(session, editor, ready);
    if (kind === 'lane') return new VamMap(session, editor, ready);
}
