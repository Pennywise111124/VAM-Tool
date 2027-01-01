/** Who sees which page, and what a project needs next. No calls here, so it is tested without a browser. */
export interface Me { user_id: number; username: string; is_lead: boolean; projects: { project_id: number; name: string; class_version?: string; roles: string[] }[] }

export const WORK_ROLES = ['annotator', 'review1', 'review2'];

export function abilities(me: Me) {
  const roles = me.projects.flatMap((p) => p.roles);
  const manages = me.is_lead || roles.includes('manager');
  return {
    lead: me.is_lead,
    manages,
    works: roles.some((r) => WORK_ROLES.includes(r)),
    // Someone in no project yet may still look at data of their own.
    prepares: manages || !roles.length,
  };
}

/** First page after signing in: the work queue for those who draw or review, the projects for those who only manage. */
export function homeOf(me: Me) {
  const { works, manages } = abilities(me);
  return !works && manages ? '/vam-projects/list' : '/vam-tasks/mine';
}

/** The list pages a person can come from. The start page picks the first page for each person. */
const LISTS = /^\/(vam-tasks|vam-projects|datasets)(\/|$)/;

/** Where Close leads: the page this tab showed before the editor, or the start page when it was opened by a link. */
export function pageBefore(kept: string | null | undefined) {
  return '/#' + (kept && LISTS.test(kept) ? kept : '/');
}

/** @param need a value of meta.need in the routes */
export function canSee(need: string | undefined, me: Me) {
  const can = abilities(me);
  return need === 'lead' ? can.lead : need === 'manages' ? can.manages : need === 'prepares' ? can.prepares : true;
}

/** A task needs three different people, so one person with all three roles is not enough. */
export function hasTeam(members: any[]) {
  const [a, b, c] = WORK_ROLES.map((role) => members.filter((m) => m.active && m.role === role).map((m) => m.user_id));
  return a.some((x) => b.some((y) => y !== x && c.some((z) => z !== x && z !== y)));
}

export interface SetupStep { tab: string; title: string; hint: string; done: boolean }
export function setupSteps(members: any[], known: { datasets: any[]; sequences: any[] }, all: any[]): SetupStep[] {
  const tasks = all.filter((t) => t.state !== 'cancelled');
  const count = (state: string) => tasks.filter((t) => t.state === state).length;
  return [
    { tab: 'members', title: 'Add members', done: hasTeam(members), hint: 'Each task needs three different people: an annotator and two reviewers.' },
    { tab: 'data', title: 'Attach data and register a sequence', done: known.sequences.some((s) => s.status === 'ready'),
      hint: known.sequences.some((s) => s.status === 'ready') ? 'A sequence is ready to be split into tasks.' : known.datasets.length ? 'Datasets are attached. Register a sequence next.' : 'Choose the image and LiDAR datasets, then match their classes.' },
    { tab: 'tasks', title: 'Create tasks', done: tasks.length > 0, hint: 'Choose a sequence, a label type and the number of frames per task.' },
    { tab: 'tasks', title: 'Assign tasks', done: tasks.length > 0 && !count('unassigned'),
      hint: count('unassigned') ? count('unassigned') + ' tasks have nobody assigned.' : 'Assign an annotator and two reviewers.' },
    { tab: 'tasks', title: 'Label and review', done: tasks.length > 0 && count('accepted') === tasks.length,
      hint: count('accepted') + ' of ' + tasks.length + ' tasks accepted.' + (count('accepted') ? ' Accepted tasks can be exported at any time.' : '') },
  ];
}

/** Numbers of one project in the list of projects */
export function progressOf(all: any[]) {
  const tasks = all.filter((t) => t.state !== 'cancelled');
  const count = (...states: string[]) => tasks.filter((t) => states.includes(t.state)).length;
  return {
    total: tasks.length, waiting: count('unassigned'), drawing: count('annotating', 'rework'), reviewing: count('review1', 'review2'), accepted: count('accepted'),
    percent: tasks.length ? Math.floor((count('accepted') * 100) / tasks.length) : 0,
  };
}
