/** Automatic check of the saved labels. The rules are on the server, docs/07_AI_QC/16_Tu_dong_hoa.md. */
import { vam } from './vam';

export const kinds = ['box2d', 'box3d'];

export const names = {
  size: 'Size',
  heading: 'Heading',
  no_heading: 'No heading',
  position: 'Position',
  class: 'Class',
  same_place: 'Same place',
} as const;

export type Finding = {
  code: keyof typeof names;
  label_id: string;
  track: string | null;
  camera: string | null;
  frame: number;
  value: number | null;
  limit: number | null;
  message: string;
  other_label_id?: string;
  other_track?: string | null;
};

export type Quality = {
  task_id: number | string;
  task_rev: number;
  findings: Finding[];
  unchecked_frames: number[];
};

type Group = {
  key: string;
  code: Finding['code'];
  label_id: string;
  track: string | null;
  frames: Finding[];
  messages: string[];
};

export function checkQuality(taskId: string | number): Promise<Quality> {
  return vam<Quality>('GET', `/tasks/${taskId}/qc`);
}

export function groupFindings(findings: Finding[]): Group[] {
  const groups = new Map<string, Group>();
  const seen = new Map<string, Set<number>>();
  const messages = new Map<string, Set<string>>();

  for (const finding of findings) {
    const { code, label_id, track, frame, message } = finding;
    const key = `${code}:${label_id}`;
    let group = groups.get(key);

    if (!group) {
      group = { key, code, label_id, track, frames: [], messages: [] };
      groups.set(key, group);
      seen.set(key, new Set());
      messages.set(key, new Set());
    }

    // Several pairs may be reported on the same frame.
    if (!seen.get(key)!.has(frame)) {
      seen.get(key)!.add(frame);
      group.frames.push(finding);
    }

    if (!messages.get(key)!.has(message)) {
      messages.get(key)!.add(message);
      group.messages.push(message);
    }
  }

  for (const group of groups.values()) {
    group.frames.sort((a, b) => a.frame - b.frame);
  }

  return [...groups.values()];
}

export function qualityPrompt(quality: Quality): string {
  const counts = new Map<Finding['code'], number>();

  for (const { code } of quality.findings) {
    counts.set(code, (counts.get(code) || 0) + 1);
  }

  const lines = ['Automatic check of the saved labels', ''];

  if (counts.size) {
    lines.push('Warnings by type');
    for (const code of Object.keys(names) as Finding['code'][]) {
      const count = counts.get(code);
      if (count) lines.push(`${names[code]}: ${count}`);
    }
  } else {
    lines.push('No warnings');
  }

  lines.push(
    `Frames without motion checks: ${quality.unchecked_frames.length}`,
    '',
    'These warnings may be valid labels.',
    'Click Cancel to look at them.',
    'To keep the labels unchanged, enter a reason and click OK.',
  );

  return lines.join('\n');
}

type Decision = { go: false } | { go: true; reason?: string };

export async function askBeforeSubmit(
  task_id: string | number,
  kind: string,
  taskRev: number,
): Promise<Decision> {
  if (!kinds.includes(kind)) return { go: true };

  const quality = await checkQuality(task_id);

  if (quality.task_rev !== taskRev) {
    throw new Error('The saved labels have changed. Check them again before submitting.');
  }

  if (!quality.findings.length && !quality.unchecked_frames.length) {
    return { go: true };
  }

  const question = qualityPrompt(quality);
  let message = question;

  while (true) {
    const answer = window.prompt(message, '');

    if (answer === null) {
      // The panel shows what the question was about.
      window.dispatchEvent(new Event('vam-quality-check'));
      return { go: false };
    }

    const reason = answer.trim().slice(0, 2000).trim();
    if (reason) return { go: true, reason };

    message = 'A reason is required.\n\n' + question;
  }
}
