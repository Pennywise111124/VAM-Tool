import { getToken } from '/@/utils/auth';
import { setVamToken, vam } from '../../../../shared/vam';
import type { Me } from '../../../../shared/flow';

let held: { token: string; me: Promise<Me> } | undefined;

/** The signed-in person with their projects. Asked once per sign-in, or again with fresh. */
export function whoAmI(fresh = false): Promise<Me> {
  const token = String(getToken() || '');
  setVamToken(token);
  if (fresh || held?.token !== token) {
    const me = vam<Me>('GET', '/me');
    held = { token, me };
    me.catch(() => (held = undefined));
  }
  return held!.me;
}
