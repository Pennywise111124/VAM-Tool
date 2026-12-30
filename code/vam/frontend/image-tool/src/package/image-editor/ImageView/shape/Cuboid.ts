import Konva from 'konva';
import { AnnotateClassName } from '../type';
import Line from './Line';

const EDGES = [[4, 5, 6, 7, 4], [0, 4], [1, 5], [2, 6], [3, 7], [0, 1, 2, 3, 0]];

/** 8 corners on the image: top left, top right, bottom right, bottom left of the front, then of the back */
export default class Cuboid extends Line {
  className = 'cuboid' as AnnotateClassName;

  _sceneFunc(context: Konva.Context) {
    const { points } = this.attrs;
    if (points?.length !== 8) return;
    context.beginPath();
    EDGES.forEach((edge) => {
      edge.forEach((e, i) => {
        if (i) context.lineTo(points[e].x, points[e].y);
        else context.moveTo(points[e].x, points[e].y);
      });
    });
    context.strokeShape(this);
  }
  newShape() {
    return new Cuboid();
  }
}
