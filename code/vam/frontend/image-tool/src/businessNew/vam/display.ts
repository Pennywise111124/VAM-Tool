import { watch } from 'vue';
import type Editor from '../common/Editor';
import { BackgroundGroup } from 'image-editor/ImageView';
import { settings } from '../../../../shared/settings';

const PLACE = 'vam-display-2d';
/** The display settings of Xtreme1 that a labeling task offers, with their usual values */
export const USUAL = {
  brightness: 0, contrast: 0, imageSmoothing: true,
  baseFillOpacity: 0.2, strokeWidth: 2, maskOpacity: 0.45, showClassTitle: true, showSizeTips: true, colorByObject: false, snapToPoint: false,
  helperLine: { showLine: false, lineColor: '#ffffff' },
  bisectrixLine: { enable: false, vertical: 3, horizontal: 3, width: 1, color: '#b3e08fb3' },
};
const copy = (e: any) => JSON.parse(JSON.stringify(e));

export function resetDisplay(editor: Editor) {
  Object.entries(copy(USUAL)).forEach(([key, value]: [string, any]) => {
    const { config } = editor.state as any;
    if (typeof value === 'object') Object.assign(config[key], value);
    else config[key] = value;
  });
}
/** Applies the settings to the picture and remembers them on this computer. */
export function useDisplay(editor: Editor) {
  const { config } = editor.state as any;
  resetDisplay(editor);
  try {
    const saved = JSON.parse(localStorage.getItem(PLACE) || '{}');
    Object.keys(USUAL).filter((e) => e in saved).forEach((key) => {
      if (typeof config[key] === 'object') Object.assign(config[key], saved[key]);
      else config[key] = saved[key];
    });
  } catch {
    // The usual values are fine.
  }
  const ready = () => !!editor.mainView;
  let waiting = 0;
  watch(() => [config.brightness, config.contrast, settings.saturation], () => {
    cancelAnimationFrame(waiting);
    waiting = requestAnimationFrame(() => ready() && BackgroundGroup.getInstance().updateBackgroundStyle());
  });
  watch(() => config.imageSmoothing, (on) => ready() && editor.mainView.imageSmoothing(on));
  watch(() => [config.strokeWidth, config.baseFillOpacity], () => {
    config.baseLineWidth = config.strokeWidth - 1;
    if (ready()) editor.mainView.draw();
  }, { immediate: true });
  watch(() => [settings.fillOthers, settings.pointSize, settings.text, settings.textSize], () => {
    if (!ready()) return;
    (editor.mainView.currentEditTool as any)?.updateTransformer?.();
    editor.mainView.draw();
  });
  watch(() => config.colorByObject, () => {
    if (!ready()) return;
    editor.state.frames.forEach((e) => editor.mainView.updateObjectByUserData((editor.dataManager.getFrameObject(e.id) || []) as any));
    editor.mainView.updateToolStyleByClass();
    window.dispatchEvent(new Event('vam-refresh'));
  });
  watch(() => config.bisectrixLine, () => ready() && BackgroundGroup.getInstance().updateEquisector(), { deep: true });
  watch(() => Object.keys(USUAL).map((e) => config[e]), () => {
    try {
      localStorage.setItem(PLACE, JSON.stringify(Object.fromEntries(Object.keys(USUAL).map((e) => [e, config[e]]))));
    } catch {
      // They hold until the page is closed.
    }
  }, { deep: true });
}
