import { MsgType } from 'image-editor';
import { useInjectBSEditor } from '../context';
import { FlowAction, IPageHandler } from '../types';
import { ButtonCancel, ButtonDiscard, ButtonSave } from '../configs/ui';
import { closeTab } from '../utils';
import VamSession from '../vam/VamSession';
import { setVamToken, vamMessage } from '../../../../shared/vam';
import { requestConfig } from '../api/base';

/** Opens a VAM task. Whatever goes wrong here, the original flow is never used instead. */
export function vam(): IPageHandler {
  const editor = useInjectBSEditor();
  const { bsState } = editor;
  const taskId = String(bsState.query.vamTaskId || '');
  const session = new VamSession(editor, taskId);

  bsState.vam = {
    taskId,
    kind: '',
    taskRev: 0,
    editing: false,
    message: '',
    canRetake: false,
    asking: false,
    stale: false,
    unconfirmed: false,
    savedAt: '',
  };
  editor.vam = session;

  async function init() {
    setVamToken(requestConfig.token);
    editor.showLoading(true);
    try {
      if (!/^\d{1,18}$/.test(taskId)) throw new Error('The task number in the address is not valid');
      await session.open();
      await editor.loadManager.loadSceneData(0);
      const first = Number(bsState.query.frame);
      const index = editor.state.frames.findIndex((e) => e.vamFrame === first);
      if (index > 0) await editor.loadFrame(index);
      session.begin();
      const target = bsState.query.label;
      if (session.isBox && target) {
        const objects = editor.dataManager.getFrameObject(editor.getCurrentFrame().id) || [];
        const hit = objects.find((o:any) => session.labelId(o) === target);
        if (hit) editor.selectObject(hit as any);
      }
    } catch (e: any) {
      await session.lease.release();
      session.readOnly(vamMessage(e), false);
      editor.showMsg(MsgType.error, vamMessage(e));
    }
    editor.showLoading(false);
  }

  async function onClose() {
    if (editor.needSave()) {
      const buttons = [ButtonCancel, ButtonDiscard];
      if (bsState.vam?.editing) buttons.push(ButtonSave);
      const action = await editor
        .showModal('confirm', {
          title: editor.lang('Save Changes'),
          data: { subContent: editor.lang('Do you want to save changes?'), buttons },
        })
        .catch(() => ButtonCancel.action);
      if (action === ButtonSave.action) {
        if (!(await session.save())) return;
      } else if (action !== ButtonDiscard.action) return;
      editor.frameChangeToggle(false);
    }
    await session.lease.release();
    closeTab();
  }

  function onAction(action: FlowAction) {
    if (action === FlowAction.save) editor.save();
    else if (action === FlowAction.close) onClose();
  }

  return { init, onAction };
}
