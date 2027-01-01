import { IAction, IPageHandler } from '../type';
import { useInjectEditor } from '../state';
import { requestConfig } from '../api/base';
import VamSession from '../vam/VamSession';
import { failed } from '../../../shared/failure';
import { setVamToken, vamMessage } from '../../../shared/vam';

/** Opens a VAM task. Whatever goes wrong here, the original flow is never used instead. */
export function vam(): IPageHandler {
    const editor = useInjectEditor();
    const taskId = new URLSearchParams(location.search).get('vamTaskId') || '';
    const session = new VamSession(editor, taskId);
    editor.vam = session;

    async function init() {
        setVamToken(requestConfig.token);
        editor.showLoading(true);
        try {
            if (!/^\d{1,18}$/.test(taskId)) throw new Error('The task number in the address is not valid');
            await session.open();
            await editor.loadManager.loadAllObjects();
            const first = Number(editor.bsState.query.frame);
            const index = editor.state.frames.findIndex((e) => session.numberOf(e) === first);
            await editor.loadFrame(Math.max(index, 0), false);
            session.begin();
            const target = session.labels.find(l => l.id === editor.bsState.query.label);
            if (target) editor.selectByTrackId(target.track);
        } catch (e: any) {
            await session.close();
            session.readOnly(vamMessage(e));
            failed(e);
        }
        editor.showLoading(false);
    }
    function onAction(action: IAction) {
        if (action === 'save') session.save();
    }
    return { init, onAction };
}
