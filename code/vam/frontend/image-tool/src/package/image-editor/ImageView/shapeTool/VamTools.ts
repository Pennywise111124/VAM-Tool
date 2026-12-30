import Konva from 'konva';
import { cuboidFrom } from '../../../../../../shared/shapes';
import { Vector2 } from '../../types';
import { Cuboid, Ellipse, Line, Points, Rect, Shape } from '../shape';
import * as utils from '../../utils';
import PolylineTool from './PolylineTool';
import RectTool from './RectTool';

/** Drawing tools that the original editor does not have */
export class EllipseTool extends RectTool {
  name = 'ellipse' as any;

  onDraw(rect?: any) {
    const { x, y, width, height } = (rect as Rect)?.attrs || {};
    super.onDraw(rect && new Ellipse({ x, y, width, height }));
  }
}

/** Each click adds a point. Enter ends the object, as for a line. */
export class PointsTool extends PolylineTool {
  name = 'points' as any;
  _minPointNum = 1;

  onDraw(line?: any) {
    super.onDraw(line && new Points({ points: (line as Line).attrs.points }));
  }
  finishes() {
    return false;
  }
  initEditObject() {
    super.initEditObject();
    dropLines(this.editGroup);
  }
  updateLastHolderLine() {
    this.currentAnchor.show();
  }
  updateHolder() {
    super.updateHolder();
    this.holder.hide();
  }
}

/** A drag or two clicks draw the front face. After that each corner can be dragged. */
export class CuboidTool extends PolylineTool {
  name = 'cuboid' as any;

  onMouseDown(e: Konva.KonvaEventObject<MouseEvent>, point: Vector2) {
    this.addPoint(point);
    if (this.points.length < 2) return this.updateHolder();
    const front = utils.getRectFromPoints(this.points as any);
    if (Math.abs(front.width) < 1 || Math.abs(front.height) < 1) return this.undoDraw();
    this.onDraw(new Cuboid({ points: cuboidFrom(front) }));
    this.onDrawEnd();
    this.clearDraw();
  }
  onMouseUp(e: Konva.KonvaEventObject<MouseEvent>, point: Vector2) {
    const [start] = this.points;
    if (this.points.length !== 1) return;
    if (Math.hypot(point.x - start.x, point.y - start.y) * this.view.stage.scaleX() > 6) this.onMouseDown(e, point);
  }
  onMouseMove(e: Konva.KonvaEventObject<MouseEvent>, point: Vector2) {
    this.currentAnchor.position(point);
    this.currentAnchor.show();
    if (this.points.length !== 1) return;
    const { x, y, width, height } = utils.getRectFromPoints([this.points[0], point]);
    this.holder.setAttrs({
      points: [
        { x, y },
        { x: x + width, y },
        { x: x + width, y: y + height },
        { x, y: y + height },
        { x, y },
      ],
    });
    this.holder.show();
    this.onDrawChange();
  }
  updateHolder() {
    this.currentAnchor.show();
  }
  stopCurrentDraw() {
    // The second click ends the drawing, half a face is nothing.
  }
  initEditObject() {
    super.initEditObject();
    dropLines(this.editGroup);
  }
  onToolDelete() {
    // A cuboid always has 8 corners.
  }
}

/** Without the lines between the corners no click can add a corner. */
function dropLines(group: Konva.Group) {
  const lines = (group.children || []).filter((e) => e instanceof Line) as Shape[];
  lines.forEach((e) => e.destroy());
}
