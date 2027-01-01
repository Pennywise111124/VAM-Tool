import { shallowRef, triggerRef } from 'vue';

/** The issues of the open task that are not closed yet. The page that reads them publishes them. */
export const issues = shallowRef<any[]>([]);
window.addEventListener('vam-issues', (e: any) => {
  issues.value = e.detail;
  // The same list may come again with other contents.
  triggerRef(issues);
});

/** Issues about a spot of a frame. Without a camera the spot is in the point cloud. */
export const spotsOn = (frame?: number, camera?: string) =>
  issues.value.filter(({ anchor }) => anchor.position && anchor.frame === frame && (!camera || !anchor.camera || anchor.camera === camera));

/** What an issue is about, in words. An edited mask gets a new id, so its label may be gone. */
export function aboutIssue(anchor: any, nameOf?: (labelId: string) => string) {
  if (anchor.label_id) return nameOf?.(anchor.label_id) || 'The object was changed or deleted';
  return anchor.position ? 'Marked spot' : 'Whole frame';
}
