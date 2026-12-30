import Konva from 'konva';
import { AnnotateClassName } from '../type';
import Rect from './Rect';

/** An ellipse kept as the box around it, so moving, resizing and turning work as for a box. */
export default class Ellipse extends Rect {
  className = 'ellipse' as AnnotateClassName;

  _sceneFunc(context: Konva.Context) {
    const { width, height } = this.attrs;
    context.beginPath();
    context.ellipse(width / 2, height / 2, Math.abs(width / 2), Math.abs(height / 2), 0, 0, 2 * Math.PI);
    context.closePath();
    context.fillStrokeShape(this);
  }
  getArea() {
    return (super.getArea() * Math.PI) / 4;
  }
  newShape() {
    return new Ellipse();
  }
}
