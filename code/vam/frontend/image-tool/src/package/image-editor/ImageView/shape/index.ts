import Shape from './Shape';
import Circle from './Circle';
import Anchor from './Anchor';
import KeyPoint from './Keypoint';
import Rect from './Rect';
import Line from './Line';
import Polygon from './Polygon';
import Ellipse from './Ellipse';
import Points from './Points';
import Cuboid from './Cuboid';
import Tag from './Tag';

export { Shape, Circle, Anchor, KeyPoint, Rect, Line, Polygon, Ellipse, Points, Cuboid, Tag };
export type AnnotateObject = Shape;
export type AnnotateClassName = 
  | 'rect'
  | 'polyline'
  | 'polygon'
  | 'key-point'
  | 'ellipse'
  | 'points'
  | 'cuboid'
  | 'tag';
