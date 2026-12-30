import Konva from 'konva';
import { AnnotateClassName } from '../type';
import Line from './Line';

/** Several points of one object */
export default class Points extends Line {
  className = 'points' as AnnotateClassName;

  _sceneFunc(context: Konva.Context) {
    const { points } = this.attrs;
    const radius = 4 / (this.getStage()?.scaleX() || 1);
    context.beginPath();
    points?.forEach(({ x, y }) => {
      context.moveTo(x + radius, y);
      context.arc(x, y, radius, 0, 2 * Math.PI, false);
    });
    // The setter also keeps the colour that the editor's own context reads.
    if (this.fill() !== this.stroke()) this.fill(this.stroke());
    context.fillStrokeShape(this);
  }
  newShape() {
    return new Points();
  }
}
