<template>
    <div class="view-2d">
        <div class="view-2d-proxy" ref="proxy"> </div>
        <div class="view-2d-wrap" ref="wrap">
            <Image2D
                v-for="index in shown"
                :key="index"
                :data-index="index"
                :class="{ moving: index === moving }"
                :img-index="index"
                :height="sizes[nameOf(index)]?.h"
                :style="{ width: `${((sizes[nameOf(index)]?.w || COLUMNS) / COLUMNS) * 100}%` }"
                @close="toggle(index)"
                @drag="drag(index, $event)"
                @move="move(index, $event)"
                @resize="resize(index, $event)"
                @reset="reset(index)"
            />
            <div v-if="moving >= 0" class="slot" :style="slot"></div>
            <button v-for="index in hidden" :key="'show' + index" class="reopen" @click="toggle(index)"
                >Show {{ nameOf(index) }}</button
            >
        </div>
    </div>
</template>

<script setup lang="ts">
    import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue';
    import { Image2DRenderProxy } from 'pc-render';
    import Image2D from './Image2D.vue';
    import { useInjectEditor } from '../../state';
    import { useProvideProxy } from './useProxy';
    // ***************Props and Emits***************

    // *********************************************
    let proxy = ref<HTMLDivElement | null>(null);
    let wrap = ref<HTMLDivElement | null>(null);
    let editor = useInjectEditor();
    let state = editor.state;

    let renderProxy = new Image2DRenderProxy(editor.pc);
    // @ts-ignore
    window.renderProxy = renderProxy;
    useProvideProxy(renderProxy);

    // let containerHeight = computed(() => {
    //     return (
    //         Math.round(
    //             (state.config.view2DWidth / state.config.aspectRatio) * state.imgViews.length,
    //         ) + 2
    //     );
    // });
    // The order, the size and the closed cameras, by name, kept for the next frames and tasks.
    // A width is a part of twelve columns, as in CVAT.
    const COLUMNS = 12;
    type Size = { w: number; h: number };
    const SAVED = 'vam-cameras';
    let saved: { order?: string[]; closed?: string[]; sizes?: Record<string, Size> } = {};
    try {
        saved = JSON.parse(localStorage.getItem(SAVED) || '{}');
    } catch {
        // the order of the data is fine
    }
    let order = ref<string[]>(saved.order || []);
    let closed = ref<string[]>(saved.closed || []);
    let sizes = ref<Record<string, Size>>(saved.sizes || {});
    let moving = ref(-1);
    let slot = reactive({ left: '', top: '', width: '', height: '' });
    const nameOf = (index: number) => state.imgViews[index]?.name || `Camera ${index + 1}`;
    const all = computed(() => {
        const place = (index: number) => {
            const n = order.value.indexOf(nameOf(index));
            return n < 0 ? order.value.length + index : n;
        };
        return state.imgViews.map((_, index) => index).sort((a, b) => place(a) - place(b));
    });
    const shown = computed(() => all.value.filter((e) => !closed.value.includes(nameOf(e))));
    const hidden = computed(() => all.value.filter((e) => closed.value.includes(nameOf(e))));

    function changed() {
        localStorage.setItem(
            SAVED,
            JSON.stringify({ order: order.value, closed: closed.value, sizes: sizes.value }),
        );
        nextTick(() => {
            editor.pc.render();
            renderProxy.render();
        });
    }
    function toggle(index: number) {
        const name = nameOf(index);
        closed.value = closed.value.includes(name)
            ? closed.value.filter((e) => e !== name)
            : [...closed.value, name];
        changed();
    }
    /** Puts a camera in the place of another one that is shown */
    function put(index: number, target: number) {
        const list = all.value.filter((e) => e !== index);
        const down = all.value.indexOf(index) < all.value.indexOf(target);
        list.splice(list.indexOf(target) + (down ? 1 : 0), 0, index);
        // Cameras that this data does not have keep their place at the end.
        const names = list.map(nameOf);
        order.value = [...names, ...order.value.filter((e) => !names.includes(e))];
        changed();
    }
    function move(index: number, step: number) {
        const target = shown.value[shown.value.indexOf(index) + step];
        if (target === undefined) return;
        put(index, target);
        nextTick(() =>
            wrap.value
                ?.querySelector<HTMLElement>(`[data-index="${index}"] [data-camera=drag]`)
                ?.focus(),
        );
    }
    let stop = () => {};
    /** Calls back until the pointer is released */
    function follow(onMove: (e: PointerEvent) => void, onEnd: () => void) {
        stop();
        stop = () => {
            stop = () => {};
            window.removeEventListener('pointermove', onMove);
            window.removeEventListener('pointerup', end);
            window.removeEventListener('pointercancel', end);
            onEnd();
        };
        const end = () => stop();
        window.addEventListener('pointermove', onMove);
        window.addEventListener('pointerup', end);
        window.addEventListener('pointercancel', end);
    }
    const tile = (index: number) =>
        wrap.value?.querySelector<HTMLElement>(`[data-index="${index}"]`);
    /** The camera goes with the pointer, and a frame shows where it will be. */
    function drag(index: number, start: PointerEvent) {
        const box = wrap.value;
        const item = tile(index);
        if (start.button !== 0 || !box || !item) return;
        const from = item.getBoundingClientRect();
        const grab = { x: start.clientX - from.left, y: start.clientY - from.top };
        // Its picture is drawn last, over the other ones.
        const at = renderProxy.views.findIndex((e) => e.container.parentElement === item);
        if (at >= 0) renderProxy.views.push(...renderProxy.views.splice(at, 1));
        let last = index;
        const place = (e: PointerEvent) => {
            const area = box.getBoundingClientRect();
            const x = e.clientX - grab.x - area.left - item.offsetLeft;
            const y = e.clientY - grab.y - area.top + box.scrollTop - item.offsetTop;
            item.style.transform = `translate(${x}px, ${y}px)`;
            Object.assign(slot, {
                left: `${item.offsetLeft}px`,
                top: `${item.offsetTop}px`,
                width: `${item.offsetWidth}px`,
                height: `${item.offsetHeight}px`,
            });
            renderProxy.render();
        };
        moving.value = index;
        place(start);
        follow(
            (e) => {
                const area = box.getBoundingClientRect();
                if (e.clientY < area.top + 30) box.scrollTop -= 12;
                if (e.clientY > area.bottom - 30) box.scrollTop += 12;
                const over = shown.value.find((other) => {
                    const rect = other === index ? undefined : tile(other)?.getBoundingClientRect();
                    return (
                        rect &&
                        e.clientX >= rect.left &&
                        e.clientX < rect.right &&
                        e.clientY >= rect.top &&
                        e.clientY < rect.bottom
                    );
                });
                // Cameras of different sizes would change places again and again under the pointer.
                if (over !== undefined && over !== last) put(index, over);
                last = over === undefined ? index : over;
                nextTick(() => moving.value === index && place(e));
            },
            () => {
                moving.value = -1;
                item.style.transform = '';
                renderProxy.render();
            },
        );
    }
    function resize(index: number, start: PointerEvent) {
        const item = tile(index);
        const picture = item?.querySelector<HTMLElement>('.render');
        if (start.button !== 0 || !wrap.value || !item || !picture) return;
        const full = wrap.value.clientWidth;
        const [width, height] = [item.offsetWidth, picture.offsetHeight];
        // Narrower than this the buttons do not fit.
        const least = Math.min(COLUMNS, Math.ceil((160 / full) * COLUMNS));
        follow(
            (e) => {
                const w = Math.round(((width + e.clientX - start.clientX) / full) * COLUMNS);
                sizes.value = {
                    ...sizes.value,
                    [nameOf(index)]: {
                        w: Math.max(least, Math.min(COLUMNS, w)),
                        h: Math.max(60, Math.round(height + e.clientY - start.clientY)),
                    },
                };
                nextTick(() => renderProxy.render());
            },
            changed,
        );
    }
    function reset(index: number) {
        const { [nameOf(index)]: _, ...rest } = sizes.value;
        sizes.value = rest;
        changed();
    }
    onBeforeUnmount(() => stop());
    onMounted(() => {
        if (proxy.value && wrap.value) {
            renderProxy.attach(proxy.value);
            wrap.value.addEventListener('scroll', () => {
                renderProxy.render();
            });
        }
    });
</script>

<style lang="less">
    .view-2d {
        position: relative;
        // overflow-y: auto;
        height: 100%;
        background: #1e1f23;

        .view-2d-proxy {
            height: 100%;
        }

        .view-2d-wrap {
            position: absolute;
            overflow-y: auto;
            inset: 0;
            display: flex;
            flex-wrap: wrap;
            align-content: flex-start;
            align-items: flex-start;
        }

        .moving {
            z-index: 3;
            outline: 2px solid #57ccef;
            outline-offset: -2px;
        }

        .slot {
            position: absolute;
            z-index: 2;
            border: 2px dashed #57ccef;
            background: rgba(87, 204, 239, 0.2);
            pointer-events: none;
        }

        .reopen {
            display: block;
            width: calc(100% - 12px);
            margin: 6px;
            padding: 4px 8px;
            border: 0;
            border-radius: 6px;
            background: #3a393e;
            color: #bec1ca;
            cursor: pointer;

            &:hover {
                color: white;
            }
        }
    }
</style>
