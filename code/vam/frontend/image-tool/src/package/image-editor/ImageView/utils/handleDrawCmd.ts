import ImageView from '../index';
import { AnnotateObject } from '../shape';
import { ShapeTool, ToolEvent } from '../shapeTool';
import { ITransform } from '../type';
import UpdateTransform from '../../common/CmdManager/cmd/UpdateTransform';
import { Event } from '../../configs';
import { MsgType } from '../../types';
import { kindOf } from '../../../../../../shared/shapes';
import { crosses } from '../../../../../../shared/mask';

/**
 * shapeTool draw
 */
let viewDraw = {} as ImageView;
let shapeToolDraw = {} as ShapeTool;
export function handleDrawToCmd(_view: ImageView, _shapeTool: ShapeTool) {
  viewDraw = _view;
  shapeToolDraw = _shapeTool;
  handleDrawToCmdClear(shapeToolDraw);

  shapeToolDraw.on('object' as ToolEvent, onObject);
  shapeToolDraw.on('draw-change' as ToolEvent, onDrawChange);
  shapeToolDraw.on('draw-clear' as ToolEvent, onDrawClear);
  shapeToolDraw.on('draw-end' as ToolEvent, onDrawEnd);
}

function onObject(shapes: AnnotateObject | AnnotateObject[]) {
  const et = viewDraw.editor;
  console.log(shapes);
  if (!shapes) return;
  if (!Array.isArray(shapes)) shapes = [shapes];
  console.log('created==>>', shapes);

  const session = (et as any).vam;
  const attach = session?.attachTrack;
  if (attach) {
    session.attachTrack = '';
    const linked = et.trackManager.getTrackObject(attach);
    const exists = et.dataManager.getFrameObject(et.getCurrentFrame().id)?.some((o: any) => o.userData.trackId === attach && o.className === shapes[0].className);
    if (!linked || exists || !session.state.editing) return;
    Object.assign(shapes[0].userData, {trackId:attach, trackName:linked.trackName, classId:linked.classId, classType:linked.classType, attrs:{}, ...session.tools.about(attach)});
    et.state.currentClass = linked.classId;
  }
  const preset = et.state.modeConfig.name === 'vamBox' && et.getClassType(et.state.currentClass);
  const kind = kindOf(shapes[0].className);
  if (preset && !(preset as any).kinds?.includes(kind)) {
    et.showMsg(MsgType.warning, `Class ${preset.name} does not use this shape. Choose another class`);
    return;
  }
  if (preset) {
    shapes.forEach(shape => Object.assign(shape.userData, { classId: preset.id, classType: preset.name, attrs: {} }));
    et.mainView.updateObjectByUserData(shapes);
  }
  if (session && !attach) shapes.forEach((shape: any) => (shape.userData.single = session.single));
  et.initIDInfo(shapes);
  et.cmdManager.withGroup(() => {
    if (et.state.isSeriesFrame && !attach) {
      et.cmdManager.execute('add-track', et.createTrackObj(shapes));
    }
    et.cmdManager.execute('add-object', shapes);
  });
  if (shapes.length > 0) {
    et.setCurrentTrack(shapes[0].userData.trackId);
    if (!preset) et.emit(Event.SHOW_CLASS_INFO, shapes);
  }
  et.emit(Event.TOOL_DRAW, 'end', shapeToolDraw.holder, shapeToolDraw);
  et.emit(Event.ANNOTATE_CREATE, shapes);
  if (session && shapes.some((e: any) => kindOf(e.className) === 'polygon2d' && crosses(e.attrs.points.map((p: any) => [p.x, p.y])))) {
    et.showMsg(MsgType.warning, 'Two sides of the polygon cross. Move its points, or undo and draw it again');
  }
  // In a VAM task the tool goes back to Select after one shape, as in CVAT. N draws the next one.
  const [shape] = shapes;
  if (session && shape) {
    window.setTimeout(() => {
      viewDraw.disableDraw();
      et.selectObject(shape);
    });
  }
}
function onDrawChange() {
  viewDraw.editor.emit(Event.TOOL_DRAW, 'change', shapeToolDraw.holder, shapeToolDraw);
}
function onDrawEnd() {
  viewDraw.editor.emit(Event.TOOL_DRAW, 'end', shapeToolDraw.holder, shapeToolDraw);
}
function onDrawClear() {
  viewDraw.editor.emit(Event.TOOL_DRAW, 'end', shapeToolDraw.holder, shapeToolDraw);
}

export function handleDrawToCmdClear(shapeTool: ShapeTool) {
  shapeTool.off('object' as ToolEvent, onObject);
  shapeTool.off('draw-change' as ToolEvent, onDrawChange);
  shapeTool.off('draw-clear' as ToolEvent, onDrawClear);
  shapeTool.off('draw-end' as ToolEvent, onDrawEnd);
}

/**
 * shapeTool edit
 */
let viewEdit = {} as ImageView;
let shapeToolEdit = {} as ShapeTool;
export function handleEditToCmd(_view: ImageView, _shapeTool: ShapeTool) {
  viewEdit = _view;
  shapeToolEdit = _shapeTool;
  handleEditToCmdClear(shapeToolEdit);

  // console.log('handleEditToCmd');
  shapeToolEdit.on('edit-start' as ToolEvent, onEditStart);
  shapeToolEdit.on('edit-change' as ToolEvent, onEditChange);
  shapeToolEdit.on('edit-end' as ToolEvent, onEditEnd);
}

let startPointsInfo: ITransform;
let object: AnnotateObject | undefined;
function onEditStart() {
  object = shapeToolEdit.object;
  if (object) {
    startPointsInfo = object.clonePointsData();
  }
}
function onEditChange() {
  // console.log('onEditChange');
  viewEdit.editor.emit(Event.TOOL_Edit, 'change', shapeToolEdit.object, shapeToolEdit);
  viewEdit.editor.dataManager.onAnnotatesChange([shapeToolEdit.object as any], 'transform');
}
function onEditEnd() {
  if (!startPointsInfo || object !== shapeToolEdit.object) return;
  if (object) {
    const endPointsInfo = object.clonePointsData();
    addEditCmd(viewEdit, object, startPointsInfo, endPointsInfo);
  }
  viewEdit.editor.emit(Event.TOOL_Edit, 'end', shapeToolEdit.object, shapeToolEdit);
}

export function handleEditToCmdClear(shapeTool: ShapeTool) {
  shapeTool.off('edit-start' as ToolEvent, onEditStart);
  shapeTool.off('edit-end' as ToolEvent, onEditEnd);
  shapeTool.off('edit-change' as ToolEvent, onEditChange);
}

export function addEditCmd(
  view: ImageView,
  object: AnnotateObject,
  startData: ITransform,
  endData: ITransform,
) {
  const editor = view.editor;
  const cmd = new UpdateTransform(editor, { objects: object, transforms: endData });
  cmd.undoData = { objects: object, transforms: startData };
  editor.cmdManager.addExecuteManually(cmd as any);
}
