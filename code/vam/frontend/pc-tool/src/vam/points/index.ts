import type Editor from '../../common/Editor';
import type VamSession from '../VamSession';
import type { VamPart } from '../part';

/** 3D segmentation: which point belongs to which object. Drawing is not written yet, see docs/03_Data/09_Du_lieu.md. */
export default class VamPoints implements VamPart {
    labels: any[] = [];

    constructor(readonly session: VamSession, readonly editor: Editor, readonly ready: boolean) {}

    load(labels: any[]) {
        this.labels = labels;
    }
    diff(): any[] {
        return [];
    }
}
