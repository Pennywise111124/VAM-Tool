<template>
    <FrameStrip :frames="frames" :index="state.frameIndex" :busy="editor.bsState.saving" :loading="loading" @go="open">
        <template v-if="editor.vam!.canSave && state.modeConfig.name === 'vam'" #start>
            <button v-for="k in STEPS" :key="k" :aria-label="NAMES[k]" :data-tool="k" :title="`${NAMES[k]} (${KEYS.box3d[k]})`" :disabled="editor.bsState.saving || !steps[k]" @click="move(k)">
                <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="icons[k]" /></svg>
            </button>
        </template>
    </FrameStrip>
</template>
<script setup lang="ts">
    import { computed, onBeforeUnmount, reactive, ref } from 'vue';
    import FrameStrip from '../../../shared/FrameStrip.vue';
    import { KEYS, NAMES } from '../../../shared/commands';
    import { icons } from '../../../shared/icons';
    import Event from '../packages/pc-editor/config/event';
    import { useInjectEditor } from '../state';

    const editor = useInjectEditor();
    const { state } = editor;
    const version = ref(0);
    const loading = ref(false);
    /** Play waits until the points of the frame are there. A person may go on at once. */
    async function open(index: number) {
        loading.value = true;
        await editor.loadFrame(index);
        if (state.frameIndex === index) loading.value = false;
    }
    const issues = ref(new Set<number>());
    const STEPS = ['undo', 'redo'] as const;
    const steps = reactive({ undo: false, redo: false });
    const { cmdManager } = editor;
    function count() {
        steps.undo = cmdManager.index >= 0;
        steps.redo = cmdManager.index < cmdManager.cmds.length - 1;
    }
    function move(k: 'undo' | 'redo') {
        cmdManager[k]();
        window.dispatchEvent(new CustomEvent('vam-tools-changed'));
    }
    const CHANGES = [Event.EXECUTE, Event.UNDO, Event.REDO, Event.RESET];
    CHANGES.forEach((e) => cmdManager.addEventListener(e, count));
    count();
    const refresh = () => version.value++;
    const mark = (e: any) => (issues.value = new Set(e.detail.map((i: any) => i.anchor.frame)));
    const frames = computed(() => {
        void version.value;
        return state.frames.map((f) => {
            const boxes = editor.dataManager.getFrameObject(f.id) as any[] | undefined;
            const labeled = boxes?.some((e) => !e.userData.outside);
            const frame = editor.vam!.numberOf(f);
            return { frame, state: f.needSave ? ('unsaved' as const) : labeled ? ('labeled' as const) : ('empty' as const), issue: issues.value.has(frame) };
        });
    });
    window.addEventListener('vam-refresh', refresh);
    window.addEventListener('vam-labels-loaded', refresh);
    window.addEventListener('vam-issues', mark);
    onBeforeUnmount(() => {
        CHANGES.forEach((e) => cmdManager.removeEventListener(e, count));
        window.removeEventListener('vam-refresh', refresh);
        window.removeEventListener('vam-labels-loaded', refresh);
        window.removeEventListener('vam-issues', mark);
    });
</script>
