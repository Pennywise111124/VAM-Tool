import type Editor from '../../common/Editor';
import type VamSession from '../VamSession';
import type { VamPart } from '../part';

/** HD map: lanes, boundaries, areas and signs in the world frame. Drawing is not written yet, see docs/06_Geometry_HDMap/15_HDMap.md. */
export default class VamMap implements VamPart {
    labels: any[] = [];

    constructor(readonly session: VamSession, readonly editor: Editor, readonly ready: boolean) {}

    load(labels: any[]) {
        this.labels = labels;
    }
    diff(): any[] {
        return [];
    }
}
