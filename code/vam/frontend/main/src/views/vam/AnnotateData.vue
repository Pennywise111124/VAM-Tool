<template>
  <Modal :visible="asking" title="Annotate" :footer="null" :width="420" @cancel="emit('close')">
    <div class="kinds">
      <Button v-for="k in IMAGE_KINDS" :key="k" size="large" block :loading="busy === k" :disabled="!!busy" @click="open(k)">{{ KINDS[k] }}</Button>
    </div>
  </Modal>
</template>
<script lang="ts" setup>
  import { computed, ref, watch } from 'vue';
  import { Button, message, Modal } from 'ant-design-vue';
  import { setVamToken, vam, vamMessage } from '../../../../shared/vam';
  import { editorUrl } from '../../../../shared/work';
  import { getToken } from '/@/utils/auth';
  import { KINDS } from './names';

  /** `data` is the clicked item or series, 0 for the whole dataset */
  const props = defineProps<{ dataset?: { id: number; type: string }; data?: number }>();
  const emit = defineEmits(['close']);
  const IMAGE_KINDS = ['box2d', 'mask2d'];
  const busy = ref('');
  const asking = computed(() => props.dataset?.type === 'IMAGE');

  watch(() => props.dataset?.id, (id) => id && !asking.value && open());

  /** The server finds the person's own task on this data, or makes one. */
  async function open(kind?: string) {
    if (busy.value) return;
    busy.value = kind || 'any';
    const wait = message.loading('Opening the editor…', 0);
    try {
      setVamToken(String(getToken() || ''));
      const task = await vam('POST', '/datasets/' + props.dataset!.id + '/open', { kind, data_id: props.data || null });
      location.assign(editorUrl(task) + '&frame=' + task.frame);
    } catch (e: any) {
      message.error(e.status === 403 ? 'You cannot annotate this dataset. Ask a manager of its project.' : vamMessage(e), 6);
      emit('close');
    } finally {
      wait();
      busy.value = '';
    }
  }
</script>
<style scoped>
  .kinds { padding: 24px; display: grid; gap: 12px; }
</style>
