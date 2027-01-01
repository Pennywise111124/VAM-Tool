import { pageBefore } from './flow';
import { vam } from './vam';

export const tools: Record<string, string> = { box2d: 'image', mask2d: 'image', box3d: 'pc', points3d: 'pc', lane: 'pc' };
/** Kinds that open in the editor but cannot be drawn there yet. Take a kind out once its tools and its saving work. */
export const viewOnly = ['points3d', 'lane'];

export function myTurn(t: any) {
  return t.role === 'annotator' ? ['rework', 'annotating'].includes(t.state)
    : ['review1', 'review2'].includes(t.role) && t.role === t.state;
}

/** Returned tasks first, then the urgent ones, then by due date. Finished ones last. */
export function byUrgency(a: any, b: any) {
  const rank = (t: any) => t.state === 'rework' ? 0 : ['accepted', 'cancelled'].includes(t.state) ? 2 : 1;
  const priority = (t: any) => ({ high: 0, low: 2 }[t.priority as string] ?? 1);
  const due = (t: any) => t.due_on || '9999';
  return rank(a) - rank(b) || priority(a) - priority(b) || (due(a) < due(b) ? -1 : due(a) > due(b) ? 1 : 0);
}

export async function listTasks(manager = false) {
  const tasks: any[] = [];
  let cursor = 0;
  do {
    const page = await vam('GET', '/tasks?' + (manager ? '' : 'mine=1&') + 'limit=100&cursor=' + cursor);
    tasks.push(...page.items);
    if (!page.next_cursor) break;
    if (page.next_cursor <= cursor) throw new Error('The rest of the list could not be loaded. Please refresh.');
    cursor = page.next_cursor;
  } while (true);
  return tasks.sort(byUrgency);
}

/** A task opened from the Datasets page has no reviewers at first. Asked before submitting, so the editor stays open for more work. */
export async function requireReviewers(taskId: any) {
  const { people } = await vam('GET', '/tasks/' + taskId);
  if (!people.review1 || !people.review2) throw new Error('Your work is saved. This task has no reviewers yet, so ask a manager to choose them before you submit.');
}

export function editorUrl(t: any) {
  return '/tool/' + tools[t.kind] + '?vamTaskId=' + t.task_id;
}

/** The sign-in page of the main app, which goes on to the page of the task. */
export function toLogin(taskId: any) {
  const task = /^\d{1,18}$/.test(String(taskId)) ? '/' + taskId : '';
  location.assign('/#/login?redirect=' + encodeURIComponent('/vam-tasks' + (task || '/mine')));
}

/** The page of the main app this tab showed last. The main app keeps it on every change of page. */
export const LAST_PAGE = 'vam-last-page';

/** Leaves the editor. A tab may only close itself when a script opened it, so it goes back to a page instead. */
let leaving = false;
export async function leaveEditor(lease: { release: () => Promise<void> }) {
  if (leaving) return;
  leaving = true;
  // The lock also ends by itself, so a lost network does not keep the person here.
  await Promise.race([lease.release(), new Promise((done) => setTimeout(done, 2000))]);
  let kept: string | null = null;
  try {
    kept = sessionStorage.getItem(LAST_PAGE);
  } catch {
    // Storage is switched off
  }
  location.assign(pageBefore(kept));
}

/** Kinds of the labels of a map task. They belong to the whole sequence. */
export const MAP_KINDS = ['lane', 'boundary', 'map_area', 'map_point'];

export function atFrame(label: any, frame: number) {
  if (MAP_KINDS.includes(label.kind)) return true;
  const shown = (k: any) => k.frame === frame && !k.outside;
  return label.data.frame === frame || label.data.keyframes?.some(shown) || label.interpolated?.some(shown);
}

// Resolve the first unresolved issue before building the editor's camera/frame list.
export async function startAtIssue(task:any, query:any) {
  if (task.state !== 'rework' || query.frame != null) return;
  const { issues } = await vam('GET', '/tasks/' + task.task_id + '/issues');
  const target = issues.find((i:any) => i.state === 'open') || issues.find((i:any) => i.state !== 'closed');
  if (!target) return;
  const {frame, label_id, camera} = target.anchor;
  query.frame = String(frame);
  if (label_id) query.label = label_id;
  if (camera) query.camera = camera;
}

// The session owns this operation so a timed-out reply is retried verbatim.
export class Reply {
  pending?: {path:string; body:any};
  busy = false;
  async send(session:any, issue:any, text:string) {
    if (this.busy || !session.lease.leaseId) return;
    this.busy = true;
    try {
      if (!this.pending) {
        if (!(await session.save())) throw new Error('Save your changes before you answer');
        if (!session.lease.leaseId) throw new Error('You no longer have the edit lock');
        this.pending = {path:'/issues/' + issue.issue_id + '/answer',body:{
          body:text.trim(), client_op:Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-'),
          task_rev:session.taskRev, lease_id:session.lease.leaseId,
        }};
      }
      session.answering = true;
      const result = await vam('POST',this.pending.path,this.pending.body);
      this.pending = undefined;
      session.taskRev = result.task_rev;
      return result.issue;
    } catch (e:any) {
      if (!e.uncertain) this.pending = undefined;
      if ([401,403,423].includes(e.status) || e.code === 'STALE_REV') {
        await session.lease.release();
        session.readOnly('The edit lock or the version has changed. Please check again.',false);
      }
      throw e;
    } finally {
      this.busy = false;
      session.answering = !!this.pending;
    }
  }
}

/**
 * Reads the labels of a task with the boxes that are filled in. A track goes on until it is marked as outside.
 * An older task may still have that switched off, so it is switched on when a person opens it to edit. Keyframes stay.
 */
export async function readLabels(session: { taskId: string; lease: { leaseId?: string } }) {
  const path = `/tasks/${session.taskId}`;
  const read = () => vam('GET', `${path}/annotations?interpolated=true`);
  const answer = await read();
  if (answer.box_mode !== 'manual' || !session.lease.leaseId) return answer;
  await vam('PATCH', `${path}/box-mode`, {
    client_op: Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-'),
    lease_id: session.lease.leaseId,
    task_rev: answer.task_rev,
    box_mode: 'interpolate',
  });
  return read();
}
