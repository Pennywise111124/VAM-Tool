/**
 * Classes and attributes of a project as the forms show them, and as the label JSON of CVAT.
 * No calls here, so it is tested without a browser. The limits are those of the server, see VamAttributeUseCase.
 */
import { keyFrom } from '../../../../shared/attributes';

export interface Row {
  id: number;
  /** Empty until the attribute is saved. After that the input and Mutable are fixed. */
  key: string;
  name: string;
  type: string;
  mutable: boolean;
  /** False when the project no longer uses it. Labels keep the values they have. */
  active: boolean;
  list: string[];
  /** Saved values. They cannot be taken out, because labels may use them. */
  old: string[];
  min: any;
  max: any;
  step: any;
  default: any;
}
export const TYPES: Record<string, string> = { select: 'Select', radio: 'Radio', checkbox: 'Checkbox', number: 'Number', text: 'Text' };
/** The same colors as in the editors. */
const COLORS: Record<string, string> = { vehicle: '#ffb300', pedestrian: '#e91e63', cyclist: '#00bcd4', sign: '#8bc34a',
  road_surface: '#90a4ae', building: '#a1887f', vegetation: '#2e7d32', lane: '#42a5f5', lane_line: '#fff176', road_edge: '#ff7043',
  crosswalk: '#ba68c8', speed_bump: '#ffa726', stop_sign: '#ef5350',
};
export const colorOf = (key: string) => COLORS[key] || '#b39ddb';
export const isChoice = (r: { type: string }) => r.type === 'select' || r.type === 'radio';

let count = 0;
export function toRow(a: any = {}): Row {
  const { min = 0, max = 100, step = 1 } = (a.type === 'number' && a.options) || {};
  const list = Array.isArray(a.options) ? a.options : [];
  return {
    id: ++count, key: a.key || '', name: a.name || '', type: a.type || 'select', mutable: !!a.mutable, active: a.active !== false,
    list: [...list], old: a.key ? [...list] : [], min, max, step,
    default: a.default === undefined || a.default === null || a.default === false ? '' : a.default,
  };
}
/** Adds typed or pasted values. Commas and new lines separate them. */
export function addValues(r: Row, text: string) {
  text.split(/[\n,]/).map((e) => e.trim()).filter(Boolean).forEach((e) => r.list.includes(e) || r.list.push(e));
}

function problemOf(r: Row, saved: any): string {
  if (!r.name.trim()) return 'Give this attribute a name.';
  if (r.name.trim().length > 100) return 'The name can have at most 100 characters.';
  if (isChoice(r)) {
    if (!r.list.length) return 'Add at least one value.';
    if (r.list.length > 200) return 'An attribute can have at most 200 values.';
    if (r.list.some((e) => e.length > 100)) return 'A value can have at most 100 characters.';
  }
  if (r.type === 'number') {
    if (![r.min, r.max, r.step].every((e) => typeof e === 'number' && Number.isFinite(e)) || r.min > r.max || r.step <= 0) return 'Set a minimum, a maximum and a step above 0.';
    if (r.default !== '' && (!Number.isFinite(r.default) || r.default < r.min || r.default > r.max)) return 'The default is out of range.';
    const range = saved?.type === 'number' && saved.options;
    if (range && (r.min > range.min || r.max < range.max)) return `The range can only be widened. It was ${range.min} to ${range.max}.`;
  }
  if (r.type === 'text' && String(r.default).length > 1000) return 'The default can have at most 1000 characters.';
  return '';
}
/** What is wrong, by row id. Empty when the class can be saved. */
export function problemsOf(rows: Row[], saved: any[] = []): Record<number, string> {
  const found: Record<number, string> = {};
  const names = new Set<string>();
  rows.forEach((r) => {
    const name = r.name.trim().toLowerCase();
    const text = problemOf(r, saved.find((e) => e.key === r.key)) || (r.active && names.has(name) ? 'Another attribute has the same name.' : '');
    if (r.active) names.add(name);
    if (text) found[r.id] = text;
  });
  if (rows.length > 50) found[rows[50].id] = 'A class can have at most 50 attributes.';
  return found;
}
/** The rows as the server takes them */
export function toAttributes(rows: Row[]): any[] {
  const taken = rows.map((r) => r.key).filter(Boolean);
  return rows.map((r) => {
    const key = r.key || keyFrom(r.name, taken);
    if (!r.key) taken.push(key);
    const options = isChoice(r) ? [...r.list] : r.type === 'number' ? { min: r.min, max: r.max, step: r.step } : null;
    const value = r.default === '' || (isChoice(r) && !r.list.includes(r.default)) ? null : r.default;
    return { key, name: r.name.trim(), type: r.type, mutable: r.mutable, options, default: value, active: r.active };
  });
}
/** Attributes for the card on the right, before anything is saved */
export function toPreview(rows: Row[]): any[] {
  return rows.filter((r) => r.active && r.name.trim() && !problemOf(r, null)).map((r) => ({
    key: String(r.id), name: r.name, type: r.type, mutable: r.mutable, active: true,
    options: isChoice(r) ? r.list : { min: r.min, max: r.max, step: r.step },
    default: isChoice(r) ? (r.list.includes(r.default) ? r.default : r.list[0]) : r.default !== '' ? r.default : r.type === 'checkbox' ? false : r.type === 'number' ? r.min : '',
  }));
}

/** The labels as CVAT writes them on its Raw tab, so they can be copied to CVAT too */
export function toCvat(classes: any[]): string {
  return JSON.stringify(classes.map((c) => ({
    name: c.name, color: colorOf(c.key), type: 'any',
    attributes: (c.attributes || []).filter((a: any) => a.active).map((a: any) => {
      const start = a.type === 'checkbox' ? String(a.default === true) : String(a.default ?? '');
      const values = a.type === 'number' ? [a.options.min, a.options.max, a.options.step].map(String) : a.type === 'checkbox' || a.type === 'text' ? [start] : a.options;
      return { name: a.name, input_type: a.type, mutable: a.mutable, values, default_value: start };
    }),
  })), null, 2);
}

export interface Plan { key: string; name: string; color: string; attributes: any[]; added: string[]; changed: string[]; kept: string[] }
export interface Reading {
  /** All of them, so the text can be put right in one go. Nothing can be saved while there is one. */
  errors: string[];
  /** Parts of the JSON that VAM has no use for */
  ignored: string[];
  /** Only the classes that change */
  plans: Plan[];
}
function parse(text: string) {
  try {
    return { data: JSON.parse(text) };
  } catch (e: any) {
    const message = String(e.message);
    const at = /position (\d+)/.exec(message);
    const before = text.slice(0, at ? Number(at[1]) : /end of/i.test(message) ? text.length : 0).split('\n');
    const where = at || /end of/i.test(message) ? ` Look at line ${before.length}, column ${before[before.length - 1].length + 1}.` : '';
    return { error: `This is not valid JSON.${where}` };
  }
}
const quote = (list: string[]) => list.join(', ');

function readAttribute(a: any, where: string, errors: string[]): Row | null {
  const before = errors.length;
  const fail = (text: string) => errors.push(`${where}: ${text}`);
  if (typeof a !== 'object' || !a || Array.isArray(a)) return fail('must be an object.'), null;
  if (typeof a.name !== 'string' || !a.name.trim()) return fail('needs a name.'), null;
  const label = `${where} “${a.name}”`;
  const bad = (text: string) => errors.push(`${label}: ${text}`);
  const type = String(a.input_type ?? '').toLowerCase();
  if (!(type in TYPES)) bad(`input_type must be ${quote(Object.keys(TYPES))}.`);
  if (typeof a.mutable !== 'boolean') bad('mutable must be true or false.');
  if (!Array.isArray(a.values) || !a.values.length || !a.values.every((e: any) => typeof e === 'string')) bad('values must be a list of texts with at least one item.');
  if (a.default_value !== undefined && a.default_value !== null && typeof a.default_value !== 'string') bad('default_value must be a text.');
  if (errors.length > before) return null;
  const values: string[] = a.values.map((e: string) => e.trim());
  const start = a.default_value ? a.default_value.trim() : '';
  const row = toRow({ name: a.name.trim(), type, mutable: a.mutable });
  if (isChoice(row)) {
    if (values.some((e) => !e)) bad('a value is empty.');
    if (new Set(values).size !== values.length) bad('values are repeated.');
    if (start && !values.includes(start)) bad(`the default “${start}” is not one of the values.`);
    row.list = values;
    row.default = start;
  } else if (type === 'number') {
    const numbers = values.map((e) => (e ? Number(e) : NaN));
    if (numbers.length !== 3 || !numbers.every(Number.isFinite)) return bad('values must be three numbers: minimum, maximum and step.'), null;
    [row.min, row.max, row.step] = numbers;
    row.default = start ? Number(start) : '';
  } else if (type === 'checkbox') {
    const value = (start || values[0]).toLowerCase();
    if (value !== 'true' && value !== 'false') bad('the value must be “true” or “false”.');
    row.default = value === 'true' ? true : '';
  } else row.default = start || values[0];
  const problem = problemOf(row, null);
  if (problem && errors.length === before) bad(problem);
  return errors.length > before ? null : row;
}

/**
 * Works out what a label JSON of CVAT would change. It only adds and changes. What the JSON leaves out stays,
 * because labels may use it already.
 */
export function readCvat(text: string, classes: any[]): Reading {
  const { data, error } = parse(text);
  const reading: Reading = { errors: error ? [error] : [], ignored: [], plans: [] };
  if (error) return reading;
  const { errors, ignored, plans } = reading;
  if (!Array.isArray(data)) return errors.push('The JSON must be a list of labels, as on the Raw tab of CVAT.'), reading;
  if (!data.length) return errors.push('The list of labels is empty.'), reading;
  const seen = new Set<string>();
  const colors: string[] = [], shapes: string[] = [];
  data.forEach((label: any, n: number) => {
    if (typeof label !== 'object' || !label || typeof label.name !== 'string' || !label.name.trim()) return void errors.push(`Label ${n + 1}: needs a name.`);
    const name = label.name.trim(), where = `Label “${name}”`;
    if (label.type === 'skeleton') return void errors.push(`${where}: VAM has no skeletons. Take this label out.`);
    if (label.type === 'tag') return void errors.push(`${where}: a tag for whole frames. Take it out here and add it under Frame tags below.`);
    const target = classes.find((c) => c.name.toLowerCase() === name.toLowerCase() || c.key === name.toLowerCase());
    if (!target) return void errors.push(`${where}: not a class of this project. Use one of: ${quote(classes.map((c) => c.name))}.`);
    if (seen.has(target.key)) return void errors.push(`${where}: appears twice.`);
    seen.add(target.key);
    if (!Array.isArray(label.attributes)) return void errors.push(`${where}: attributes must be a list. Use [] for none.`);
    if (label.color && String(label.color).toLowerCase() !== colorOf(target.key)) colors.push(target.name);
    if (label.type && label.type !== 'any') shapes.push(target.name);

    const saved: any[] = target.attributes || [];
    const rows = saved.map(toRow), given: Row[] = [];
    const added: string[] = [], changed: string[] = [], kept: string[] = [];
    label.attributes.forEach((a: any, i: number) => {
      const row = readAttribute(a, `${where}, attribute ${typeof a?.name === 'string' && a.name.trim() ? '' : i + 1}`.replace(/ $/, ''), errors);
      if (!row) return;
      const same = row.name.toLowerCase();
      if (given.some((e) => e.name.toLowerCase() === same)) return void errors.push(`${where}, attribute “${row.name}”: appears twice.`);
      given.push(row);
      const match = (e: Row) => e.name.trim().toLowerCase() === same;
      const old = rows.find((e) => e.key && e.active && match(e)) || rows.find((e) => e.key && match(e));
      if (!old) {
        rows.push(row);
        added.push(`${row.name} (${TYPES[row.type]}${row.mutable ? ', mutable' : ''})${isChoice(row) ? ': ' + quote(row.list) : ''}`);
        return;
      }
      if (old.type !== row.type || old.mutable !== row.mutable) {
        const how = (e: Row) => TYPES[e.type] + (e.mutable ? ', mutable' : ', not mutable');
        return void errors.push(`${where}, attribute “${row.name}”: already saved as ${how(old)}, so it cannot become ${how(row)}. Use another name.`);
      }
      const what: string[] = [];
      if (!old.active) what.push('used again');
      old.active = true;
      if (old.name !== row.name) what.push(`name was ${old.name}`);
      old.name = row.name;
      if (isChoice(row)) {
        const more = row.list.filter((e) => !old.list.includes(e)), missing = old.list.filter((e) => !row.list.includes(e));
        old.list.push(...more);
        if (more.length) what.push('new values ' + quote(more));
        if (missing.length) kept.push(`${row.name}: ${quote(missing)}`);
      } else if (row.type === 'number') {
        if (row.min > old.min || row.max < old.max) kept.push(`${row.name}: range ${old.min} to ${old.max}`);
        const min = Math.min(row.min, old.min), max = Math.max(row.max, old.max);
        if (min !== old.min || max !== old.max) what.push(`range ${min} to ${max}`);
        if (row.step !== old.step) what.push(`step ${row.step}`);
        Object.assign(old, { min, max, step: row.step });
      }
      const start = (r: Row) => (r.default !== '' ? r.default : isChoice(r) ? r.list[0] : r.type === 'number' ? r.min : r.type === 'checkbox' ? false : '');
      if (start(old) !== start(row)) what.push(`default ${start(row) === '' ? 'empty' : start(row) === true ? 'on' : start(row) === false ? 'off' : start(row)}`);
      old.default = row.default === '' && isChoice(row) ? row.list[0] : row.default === '' && row.type === 'number' ? row.min : row.default;
      if (what.length) changed.push(`${row.name}: ${what.join(', ')}`);
    });
    rows.filter((r) => r.key && r.active && !given.some((e) => e.name.toLowerCase() === r.name.trim().toLowerCase())).forEach((r) => kept.push(r.name));
    const problem = Object.values(problemsOf(rows, saved))[0];
    if (problem && !errors.length) errors.push(`${where}: ${problem}`);
    if (added.length || changed.length) plans.push({ key: target.key, name: target.name, color: colorOf(target.key), attributes: toAttributes(rows), added, changed, kept });
  });
  if (colors.length) ignored.push(`Colors of ${quote(colors)}. VAM uses one fixed color per class.`);
  if (shapes.length) ignored.push(`Shapes of ${quote(shapes)}. In VAM the label type of the task decides the shape.`);
  if (errors.length) plans.length = 0;
  return reading;
}
