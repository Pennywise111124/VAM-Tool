/** The editor of each kind of task */
export { tools as TOOLS } from '../../../../shared/work';
export const STATES: Record<string, string> = {
  unassigned: 'Unassigned',
  annotating: 'Labeling',
  review1: 'Review 1',
  review2: 'Review 2',
  rework: 'To fix',
  accepted: 'Accepted',
  cancelled: 'Cancelled',
};
export const ISSUE_STATES: Record<string, string> = { open: 'Open', answered: 'Answered', closed: 'Closed' };
/** The five kinds of task. Track or Shape is only a way to draw inside a task, never a kind of its own. */
export const KINDS: Record<string, string> = {
  box2d: '2D', mask2d: '2D Segmentation', box3d: '3D', points3d: '3D Segmentation', lane: 'HD Map',
};
export const ROLES: Record<string, string> = {
  manager: 'Manager', annotator: 'Annotator', review1: 'Review 1', review2: 'Review 2',
};
export const ACTIONS: Record<string, string> = {
  import: 'Package imported', reassign: 'Reassigned', create: 'Task created', assign: 'Assigned', save_labels: 'Labels saved', submit: 'Submitted',
  approve: 'Approved', return: 'Returned', reopen: 'Reopened', accept: 'Accepted',
  cancel: 'Cancelled', restore: 'Restored', plan: 'Due date, priority or note changed',
  issue_create: 'Issue reported', issue_answer: 'Issue answered', issue_close: 'Issue closed', issue_reopen: 'Issue reopened',
};
export function localTime(value: string) {
  const date = new Date(value);
  return isNaN(date.getTime()) ? value : date.toLocaleString('en-GB');
}
