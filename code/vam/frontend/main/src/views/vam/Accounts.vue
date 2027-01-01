<template>
  <main class="vam-work accounts">
    <div class="work-inner">
      <header class="work-row">
        <div><h1 class="sr-only">Accounts</h1><p>Create accounts for members. Then open a project and use its Members tab to give them roles.</p></div>
        <button v-if="lead" :class="{ primary: !creating }" :aria-expanded="creating" @click="creating = !creating">{{ creating ? 'Close' : '+ Create account' }}</button>
      </header>
      <p v-if="message" role="status" class="notice" :class="{ warn: failed }">{{ message }} <a v-if="failed && !lead" class="btn" href="/">Back to home</a></p>
      <p v-else-if="busy && !lead" role="status">Loading…</p>
      <div v-if="lead" class="directory">
        <form v-if="creating" class="panel form-grid lead-fields" @submit.prevent="create">
          <label>Email<input v-model.trim="email" type="email" required autocomplete="off" /></label>
          <label>Temporary password (8–64 characters, with letters and numbers)
            <input v-model="password" type="password" minlength="8" maxlength="64" required pattern="(?=.*[a-zA-Z])(?=.*[0-9]).*" autocomplete="new-password" />
          </label>
          <button class="primary" :disabled="busy">{{ busy ? 'Working…' : 'Create account' }}</button>
        </form>
        <section class="panel list-panel">
          <div class="filters">
            <label class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="M15 15l6 6"/></svg><input v-model="query" type="search" placeholder="Search name or email…" aria-label="Search accounts" /></label>
            <small>{{ shown.length }} / {{ users.length }} accounts</small>
          </div>
          <div class="account-columns" aria-hidden="true"><span>Name</span><span>Email</span></div>
          <div class="account-list">
            <div v-for="u in shown" :key="u.id" class="account-row"><strong>{{ u.nickname || u.username }}</strong><span>{{ u.username }}</span></div>
            <p v-if="!shown.length" class="empty" role="status">{{ busy ? 'Loading…' : users.length ? 'No account matches your search.' : failed ? 'Account list unavailable.' : 'No accounts yet.' }}</p>
          </div>
        </section>
      </div>
    </div>
  </main>
</template>
<script lang="ts" setup>
  import { computed, onMounted, ref } from 'vue';
  import { vam, vamMessage } from '../../../../shared/vam';
  import { pages } from './catalogue';
  import { whoAmI } from './who';
  import './workspace.less';
  import './manage.less';

  const lead = ref(false);
  const users = ref<any[]>([]);
  const query = ref('');
  const email = ref('');
  const password = ref('');
  const creating = ref(false);
  const busy = ref(false);
  const failed = ref(false);
  const message = ref('');
  const shown = computed(() => users.value.filter((u) => ((u.nickname || '') + ' ' + u.username).toLowerCase().includes(query.value.trim().toLowerCase())));

  async function guarded(work: () => Promise<void>, explain = (e: any) => vamMessage(e)) {
    if (busy.value) return;
    busy.value = true;
    failed.value = false;
    message.value = '';
    try { await work(); }
    catch (e) { failed.value = true; message.value = explain(e); }
    finally { busy.value = false; }
  }
  const create = () => guarded(async () => {
    const username = email.value;
    try {
      await vam('POST', '/accounts', { username, password: password.value.trim() });
    } finally { password.value = ''; }
    message.value = 'Account created for ' + username + '. They choose their own password at the first login.';
    if (email.value === username) email.value = '';
    // The account exists even when the list cannot be read again.
    try { users.value = await pages('user/list'); }
    catch { message.value += ' The list below could not be updated. Reload the page to see it.'; }
  }, (e) => e.code === 'INVALID_STATE' ? 'This email is already in use. Enter another one.'
    : e.code === 'PARAM_ERROR' ? 'Check the email and password. The password needs 8 to 64 characters with letters and numbers.' : vamMessage(e));
  onMounted(() => guarded(async () => {
    lead.value = (await whoAmI()).is_lead;
    if (!lead.value) throw new Error('Only a Lead can create accounts.');
    users.value = await pages('user/list');
  }));
</script>
