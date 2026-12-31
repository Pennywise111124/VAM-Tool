import { AnnotateObject, utils } from 'image-editor';
import { useInjectEditor } from '../../context';
import { ITextItem } from './type';
import { settings, textOf } from '../../../../../../shared/settings';

/** Width and height in pixels of the image */
function sizeOf(obj: AnnotateObject) {
  const { width = 0, height = 0 } = obj.attrs as any;
  return `${Math.round(Math.abs(width))} × ${Math.round(Math.abs(height))}`;
}

export default function useTags() {
  const editor = useInjectEditor();
  /**
   * result class tag
   */
  function getObjectInfo(obj: AnnotateObject) {
    const userData = editor.getUserData(obj);
    const { trackName } = userData;
    const classConfig = editor.getClassType(userData.classId || '');
    const isModel = !userData.classId && userData.modelClass;

    const scale = editor.mainView.stage.scaleX();
    const textPos = utils.getShapeRealPoint(obj, [obj.getTextPosition()])[0];
    const pos = { x: textPos.x * scale, y: textPos.y * scale };
    let className = isModel
      ? userData.modelClass
      : classConfig?.name || editor.lang('Class Required');
    let color = isModel ? '#ccc' : editor.mainView.colorOf(userData, classConfig?.color || '#f00');
    const zindex = obj.state.select ? 9 : 1;
    const size = ['rect', 'ellipse'].includes(obj.className) ? sizeOf(obj) : '';
    const text = textOf({ id: trackName, name: className, note: (editor as any).vam?.tools.of(obj).note(), size });
    const info: ITextItem[] = [{ ...pos, trackName, className, text, color, zindex, objectId: obj.uuid }];

    return info;
  }
  function getClassTags(objs: AnnotateObject[]) {
    const classTexts: ITextItem[] = [];
    let tags = 0;
    objs.forEach((obj) => {
      const info = getObjectInfo(obj);
      // Tags of the frame have no place of their own: list them down from the corner, inside the picture.
      if (obj.className === 'tag') info[0].y += (settings.textSize * 1.7 + 2) * ++tags;
      if (info[0].text) classTexts.push(...info);
    });
    return { classTexts };
  }

  return {
    getClassTags,
  };
}
