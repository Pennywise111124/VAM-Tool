import { AnnotateClassName } from '../type';
import Shape from './Shape';

/** A label for the whole frame. It has nothing to draw and is picked from the list of objects. */
export default class Tag extends Shape {
  className = 'tag' as AnnotateClassName;

  _sceneFunc() {}
  newShape() {
    return new Tag();
  }
}
