/**
 * Calls to /api/vam/v1 and the editing lease of a task. Used by main, image-tool and pc-tool.
 * It reads the HTTP status first and keeps code, message and data, unlike the original request layer.
 */
const BASE = '/api/vam/v1';
const RENEW_MS = 30 * 1000;
const TIMEOUT_MS = 30 * 1000;
/** A package holds up to 200 MB and is read as a whole */
const PACKAGE_MS = 10 * 60 * 1000;

let token = '';
export function setVamToken(value: string) {
  token = value.replace(/^Bearer\s+/i, '');
}
/** Id of the signed-in person, as the token names them, or an empty text */
export function vamUser(): string {
  try {
    return String(JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/'))).sub || '');
  } catch {
    return '';
  }
}

export class VamError extends Error {
  /** 0 when no answer came back, so the server may or may not have done the work */
  status: number;
  code: string;
  data: Record<string, any>;
  constructor(status: number, code: string, message: string, data: Record<string, any> = {}) {
    super(message);
    this.name = 'VamError';
    this.status = status;
    this.code = code;
    this.data = data || {};
  }
  get uncertain() {
    return this.status === 0 || this.status >= 500;
  }
}

async function send(method: string, path: string, body?: any, keepalive = false, extra = {}, limit = TIMEOUT_MS) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), limit);
  let response: Response;
  let content: Blob;
  try {
    response = await fetch(BASE + path, {
      method,
      keepalive,
      signal: controller.signal,
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json', ...extra },
      body: body === undefined || body instanceof Blob ? body : JSON.stringify(body),
    });
    content = await response.blob();
  } catch (e) {
    throw new VamError(0, 'NO_ANSWER', 'The server did not answer');
  } finally {
    clearTimeout(timer);
  }
  return { response, content };
}

async function toError(status: number, content: Blob) {
  try {
    const { code, message, data } = JSON.parse(await content.text());
    return new VamError(status, code, message, data);
  } catch (e) {
    return new VamError(status, 'SERVICE_ERROR', `The service returned HTTP ${status}`);
  }
}

export async function vam<T = any>(method: string, path: string, body?: any, keepalive = false): Promise<T> {
  return read(await send(method, path, body, keepalive));
}

/** Stores a file for a later save. It is not part of any label yet. */
export async function vamUpload<T = any>(path: string, file: Blob, leaseId: string): Promise<T> {
  return read(await send('PUT', path, file, false, { 'Content-Type': file.type, 'X-VAM-Lease-Id': leaseId }));
}

/** Sends a VAM package to be checked or imported. */
export async function vamPackage<T = any>(path: string, zip: Blob): Promise<T> {
  return read(await send('POST', path, zip, false, { 'Content-Type': 'application/zip' }, PACKAGE_MS));
}

async function read({ response, content }: { response: Response; content: Blob }) {
  if (response.status === 204) return undefined as any;
  if (!response.ok) throw await toError(response.status, content);
  let answer: any;
  try {
    answer = JSON.parse(await content.text());
  } catch (e) {
    throw new VamError(response.status, 'SERVICE_ERROR', 'The answer has the wrong format');
  }
  if (answer.code !== 'OK') {
    throw new VamError(response.status, answer.code, answer.message, answer.data);
  }
  return answer.data;
}

export async function vamFile(path: string): Promise<Blob> {
  const { response, content } = await send('GET', path);
  if (!response.ok) throw await toError(response.status, content);
  return content;
}

/** What to tell the person. Server messages are in English and meant for logs. */
export function vamMessage(error: any): string {
  if (!(error instanceof VamError)) return error?.message || 'Something unexpected went wrong';
  const { code, status, data } = error;
  const where = data.frame !== undefined ? ` on frame ${data.frame}` : '';
  switch (code) {
    case 'NO_ANSWER':
      return error.message;
    case 'FORBIDDEN':
      return 'You have no access to this task, or it does not exist';
    case 'LEASE_INVALID':
      return data.lease_owner_name
        ? `${data.lease_owner_name} is editing this task`
        : 'The edit lock has expired or belongs to another tab';
    case 'TASK_ACCEPTED':
      return 'The task is accepted and cannot be edited';
    case 'STALE_REV':
      return 'The labels were changed somewhere else after you loaded them';
    case 'INVALID_STATE':
      if (/Close .*issue/i.test(error.message)) return 'Close the issues before you approve';
      if (/Answer .*issue/i.test(error.message)) return 'Answer the open issues before you submit';
      if (/Report .*issue/i.test(error.message)) return 'Report at least one issue before you return the task';
      if (/list was changed by somebody else/i.test(error.message)) return 'Somebody else changed this list after you opened it. Nothing was saved. Reload the page and make your change again';
      if (/passed round 1/i.test(error.message)) return 'Whoever passed review 1 cannot do review 2 as well. Another person has to do it';
      if (/has edited labels/i.test(error.message)) return 'One of the chosen reviewers has edited labels of this task. Choose someone else to review it';
      if (/does not have the role/i.test(error.message)) return 'One of these people no longer has that role in the project. Choose someone else';
      if (/has no reviewers yet|has no data yet/i.test(error.message)) return error.message;
      if (/already belongs to a project/i.test(error.message)) return 'This dataset belongs to another project, or people have started labeling it from the Datasets page';
      return 'The task is not in a step that allows this';
    case 'INVALID_LABEL':
      return `Label ${data.label_id || ''} is not valid${where} (${data.field}): ${error.message}`;
  }
  if (status === 401) return 'Your session has expired. Please log in again';
  return `${error.message || 'Server error'} (HTTP ${status})`;
}

/** A tab keeps its id over a reload. A duplicated tab copies sessionStorage, so it takes a new one. */
function tabId() {
  const KEY = 'vam-tab-id';
  const entry = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming;
  let id = entry?.type === 'reload' ? sessionStorage.getItem(KEY) : '';
  if (!id) {
    id = Array.from(crypto.getRandomValues(new Uint8Array(12)), (e) => e.toString(16).padStart(2, '0')).join('');
    sessionStorage.setItem(KEY, id);
  }
  return id;
}

export class VamLease {
  leaseId = '';
  private taskId: string;
  private tab = tabId();
  private timer: any;
  private asking?: Promise<any>;
  private onLost: (error: VamError) => void;

  constructor(taskId: string, onLost: (error: VamError) => void) {
    this.taskId = taskId;
    this.onLost = onLost;
    window.addEventListener('pagehide', () => this.release(true));
    // Back may show a kept page whose lease is gone.
    window.addEventListener('pageshow', (event) => event.persisted && location.reload());
  }
  get path() {
    return `/tasks/${this.taskId}/lock`;
  }
  async acquire() {
    this.asking = vam('POST', this.path, { tab_id: this.tab });
    const data = await this.asking.finally(() => (this.asking = undefined));
    this.leaseId = data.lease_id;
    clearInterval(this.timer);
    this.timer = setInterval(() => this.renew(), RENEW_MS);
    return data;
  }
  private async renew() {
    const leaseId = this.leaseId;
    try {
      await vam('POST', this.path, { tab_id: this.tab, lease_id: leaseId });
    } catch (e: any) {
      // Without an answer the lease may still be alive. The next turn or the next save tells.
      if (leaseId === this.leaseId && !e.uncertain) this.lose(e);
    }
  }
  lose(error: VamError) {
    if (!this.leaseId) return;
    clearInterval(this.timer);
    this.leaseId = '';
    this.onLost(error);
  }
  async release(leaving = false) {
    // Closed while the lock was on its way: without this the task stays locked until the lease ends
    if (this.asking && !leaving) await this.asking.then(() => new Promise((done) => setTimeout(done)), () => {});
    if (!this.leaseId) return;
    const body = { tab_id: this.tab, lease_id: this.leaseId };
    clearInterval(this.timer);
    this.leaseId = '';
    await vam('DELETE', this.path, body, leaving).catch(() => {});
  }
}
