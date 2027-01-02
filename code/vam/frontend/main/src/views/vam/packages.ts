import { KINDS } from './names';

/** The server takes at most this much, zipped and unzipped. */
export const MAX_PACKAGE = 200 * 1024 * 1024;
/** Lines shown of each list. A broken package can have one for every label. */
export const SHOWN = 20;

interface Finding { task?: any; id?: any; kind?: string; frame?: number; message?: string; reason?: string; [key: string]: any }
export interface Report {
  valid: boolean;
  tasks: { source_task: number; task_id: number | null; kind: string }[];
  labels: number;
  masks: number;
  errors: Finding[];
  warnings: Finding[];
  unsupported: Finding[];
}

const count = (n: number, word: string) => n + ' ' + word + (n === 1 ? '' : 's');

export function summary({ tasks, labels }: Report) {
  const kinds = [...new Set(tasks.map((t) => KINDS[t.kind] || t.kind))].join(', ');
  return count(tasks.length, 'task') + (kinds ? ' (' + kinds + ')' : '') + ', ' + count(labels, 'label') + '.';
}

/** The task number of a warning is the one the server tried out, which nobody can look up. */
function lineOf(e: Finding, withTask: boolean) {
  const where = [withTask && e.task != null && 'Task ' + e.task, e.id && 'label ' + e.id, e.track && 'track ' + e.track, !e.id && e.kind && (KINDS[e.kind] || e.kind), e.frame != null && 'frame ' + e.frame];
  return [where.filter(Boolean).join(', '), e.message || e.reason].filter(Boolean).join(': ');
}

/** What the person has to read before confirming, the most serious first */
export function listsOf({ errors, unsupported, warnings }: Report) {
  return [
    { title: 'Errors', all: errors, open: true, task: true },
    { title: 'Left out, VAM cannot import these yet', all: unsupported, open: true, task: true },
    { title: 'Warnings', all: warnings, open: false, task: false },
  ].filter((e) => e.all.length).map(({ title, all, open, task }) => ({ title, open, total: all.length, lines: all.slice(0, SHOWN).map((e) => lineOf(e, task)) }));
}
