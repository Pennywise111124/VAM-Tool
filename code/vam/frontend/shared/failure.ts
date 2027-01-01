import { ref } from 'vue';
import { vamMessage } from './vam';

/** Why the task of this page could not be opened */
export const failure = ref<{ text: string; again: boolean }>();

/** @param error what stopped the page. Trying again does not help a person who has no access. */
export function failed(error: any) {
  failure.value = { text: vamMessage(error), again: error?.code !== 'FORBIDDEN' };
}
