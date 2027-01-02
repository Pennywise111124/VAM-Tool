<template>
  <main class="vam-work project">
    <div class="work-inner">
      <h1 class="sr-only">{{ project?.name || 'Project #' + id }}</h1>
      <nav v-if="project" class="tabs" aria-label="Project sections">
        <router-link v-for="(name,key) in TABS" :key="key" :to="link(key)" :aria-current="tab===key || (tab==='create' && key==='tasks')?'page':undefined">{{ name }}
          <b v-if="key==='tasks' && free.length" class="badge">{{ free.length }} unassigned</b></router-link>
        <small class="tab-info">#{{ id }} · {{ project.class_version }}</small>
      </nav>
      <p v-if="notice" ref="noticeBox" class="notice" :class="{warn:failed}" role="status">{{ notice }} <a v-if="failed && !project" class="btn" href="/">Back to home</a></p>
      <details v-if="results.length" class="panel results" :open="failed">
        <summary>{{ failed ? 'What was done and what was not' : 'What was done' }} · {{ results.length }}</summary>
        <p v-for="(line,n) in results" :key="n">{{ line }}</p>
      </details>
      <p v-if="busy" class="working" role="status">{{ project ? 'Working…' : 'Loading project…' }}</p>
      <fieldset v-if="project" :disabled="busy || stopped">
        <template v-if="tab==='overview' && tasksRead">
          <section class="panel">
            <h2>{{ nextStep ? 'Project steps' : 'All project steps are done' }}</h2>
            <ol class="chain">
              <li v-for="(item,n) in setup" :key="item.title" :class="{done:item.done, now:item===nextStep}" :aria-current="item===nextStep?'step':undefined">
                <span class="mark" aria-hidden="true">{{ item.done ? '✓' : n+1 }}</span>
                <div><span class="step-status">{{ item.done ? 'Done' : item===nextStep ? 'Next' : 'Later' }}</span><strong>{{ item.title }}</strong><small>{{ item.hint }}</small></div>
                <router-link class="btn" :class="item===nextStep?'primary':'quiet'" :to="link(item.title==='Create tasks' ? 'create' : item.tab)" :aria-label="(item===nextStep?'Do this step: ':'Open: ')+item.title">{{ item===nextStep ? 'Do this step' : 'Open' }}</router-link>
              </li>
            </ol>
          </section>
          <section class="panel">
            <div class="work-row"><h2>Progress</h2><small>{{ progressOf(tasks).accepted }} / {{ live.length }} tasks accepted</small></div>
            <progress :value="progressOf(tasks).accepted" :max="live.length || 1" aria-label="Accepted tasks"></progress>
            <div class="chips">
              <template v-for="(name,key) in STATES" :key="key"><button v-if="key!=='cancelled' || countOf(key)" :class="{faint:!countOf(key)}" @click="openTasks(String(key))">{{ name }} <b>{{ countOf(key) }}</b></button></template>
            </div>
          </section>
        </template>

        <section v-if="tab==='members'" class="panel members">
          <h2>Members</h2>
          <p>Each task needs three different people: an annotator, reviewer 1 and reviewer 2. One person can hold several roles.</p>
            <form class="form-grid" @submit.prevent="run(add)">
              <label>Account
                <ASelect v-model:value="member" show-search option-filter-prop="label" placeholder="Type a name or email"
                  style="width:100%" :options="users.map(u=>({value:u.id,label:(u.nickname ? u.nickname+' · ' : '')+u.username}))"/>
              </label>
              <label>Role<select v-model="role"><option v-for="(name,k) in ROLES" :key="k" :value="k">{{ name }}</option></select></label>
              <button class="primary" :disabled="!member">Add member</button>
            </form>
            <p v-if="!members.length" class="empty" v-show="!busy" role="status">The project has no members yet.</p>
            <div class="line person" v-for="p in crew" :key="p.user_id">
              <div><strong>{{ p.name }}</strong><small v-if="p.username!==p.name">{{ p.username }}</small></div>
              <span v-for="u in p.roles" :key="u.role" class="role" :class="{off:!u.active}">
                {{ ROLES[u.role] }}<template v-if="!u.active"> · Stopped</template>
                <button :aria-label="(u.active?'Stop role ':'Restore role ')+ROLES[u.role]+' of '+p.name" @click="run(()=>setActive(u))">{{ u.active ? 'Stop this role' : 'Restore role' }}</button>
              </span>
            </div>
        </section>

        <template v-if="tab==='data'">
          <details class="panel fold" :open="!bound && (!ready.length || reopened)" @toggle="reopened=($event.target as HTMLDetailsElement).open">
            <summary><h2>1. Attach datasets</h2><small v-if="known.datasets.length">Attached: {{ known.datasets.map(s=>'#'+s.dataset_id+' · '+s.name).join(', ') }}</small></summary>
            <p>Choose datasets you created. Frame names must be numbers, and the front image and the LiDAR frame must share the same number.</p>
            <div class="form-grid">
              <label>Images<select v-model="d.image" @change="clearPreview"><option :value="0">Choose an image dataset</option>
                <option v-for="s in images" :key="s.id" :value="s.id">#{{ s.id }} · {{ s.name }}</option>
              </select></label>
              <label>LiDAR and calibration<select v-model="d.lidar" @change="clearPreview"><option :value="0">Images only</option>
                <option v-for="s in clouds" :key="s.id" :value="s.id">#{{ s.id }} · {{ s.name }}</option>
              </select></label>
              <label>Source version<input v-model.trim="d.version" :disabled="locked" placeholder="For example synthetic-1"/></label>
              <button :class="{primary:!d.frames.length && !ready.length}" :disabled="!d.image" @click="run(preview)">Read frames and classes</button>
            </div>
            <template v-if="d.frames.length">
              <strong>{{ d.frames.length }} frames · {{ d.frames[0].idx }}–{{ d.frames[d.frames.length-1].idx }}</strong>
              <table v-for="ds in d.datasets" :key="ds.dataset_id" class="mapping">
                <caption>Dataset #{{ ds.dataset_id }} · {{ ds.bound?'Attached':'Not attached yet' }}</caption>
                <thead><tr><th scope="col">Class in the dataset</th><th scope="col">VAM class</th></tr></thead>
                <tbody><tr v-for="c in ds.classes" :key="c.class_id"><td>{{ c.name }}</td><td>
                  <select v-model="c.key" :disabled="ds.bound" :aria-label="'VAM class of '+c.name"><option value="">Choose a class</option>
                    <option v-for="item in classes" :key="item.key" :value="item.key">{{ item.name }}</option>
                  </select></td></tr></tbody>
              </table>
              <p>A dataset can be attached only once. After that, continue with Register a sequence below.</p>
              <button class="primary" :class="{secondary:bound}" :disabled="bound || !d.version" @click="run(bind)">Attach to project</button>
            </template>
            <router-link class="btn quiet" to="/datasets/list">No dataset yet? Upload one on the Datasets page</router-link>
          </details>
          <section class="panel">
            <h2>2. Register a sequence</h2>
            <p>A sequence is a run of consecutive frames that is split into tasks.</p>
            <div v-for="s in known.sequences" :key="s.sequence_id" class="line">
              <strong>#{{ s.sequence_id }} · {{ s.source_key }} · {{ s.dataset_version }}</strong>
              <button v-if="s.status==='ready'" :class="{primary:s===ready[ready.length-1], secondary:reopened && !!d.frames.length && !bound}" @click="useSequence(s)">Create tasks from this sequence</button><span v-else>Not ready</span>
            </div>
            <p v-if="!bound">Attach a dataset above before you register.</p>
            <details v-else class="fold registration" :open="!ready.length">
              <summary>{{ ready.length ? 'Register another sequence' : 'Sequence settings' }}</summary>
              <form @submit.prevent="run(register)">
                <div class="form-grid">
                  <label>Sequence source key<input required v-model.trim="d.source" placeholder="For example s01"/></label>
                  <label>Start time (µs)<input required type="number" min="0" v-model.number="d.start"/></label>
                  <label>Time step (µs)<input required type="number" min="1" v-model.number="d.interval"/></label>
                  <button :class="{primary:!ready.length}" :disabled="!!d.registration && !['done','failed'].includes(d.registration.state)">Register sequence</button>
                </div>
              </form>
            </details>
            <p v-if="d.registration">Sequence #{{ d.registration.sequence }} · {{ progress(d.registration) }}</p>
          </section>
        </template>

        <section v-if="tab==='create'" class="panel create">
            <h2>Create tasks</h2>
            <h3>Labels</h3>
            <p>Classes and attributes belong to the project. Most of the time there is nothing to change here.</p>
            <LabelsEditor ref="labels" :classes="classes" :affects="live.length" :store="storeLabels" />
            <FrameTags ref="tagsForm" :path="path" :tags="tags" :store="storeLabels" @saved="tags=$event" />
        </section>
        <form v-if="tab==='create'" class="create" @submit.prevent="run(create)">
          <section class="panel">
            <h3>Frames</h3>
            <p v-if="!ready.length">The project has no sequence ready yet. <router-link :to="link('data')">Register a sequence</router-link></p>
            <div v-else class="form-grid">
              <label>Sequence<select v-model="sequence" @change="run(loadSequence)">
                <option v-for="s in ready" :key="s.sequence_id" :value="s.sequence_id">#{{ s.sequence_id }} · {{ s.source_key }} · {{ s.dataset_version }}</option>
              </select></label>
              <template v-if="meta">
                <label>From frame<input required type="number" v-model.number="first"/></label>
                <label>To frame<input required type="number" v-model.number="last"/></label>
                <label>Frames per task<input required type="number" v-model.number="chunk" min="1"/></label>
              </template>
            </div>
            <p v-if="meta"><small>{{ meta.frames.length }} frames in this sequence, {{ meta.frames[0].frame }}–{{ meta.frames[meta.frames.length-1].frame }}.</small></p>
            <fieldset v-if="meta && ready.length>1" class="more-sequences">
              <legend>Also create the same tasks for</legend>
              <label v-for="s in ready.filter(s=>s.sequence_id!==sequence)" :key="s.sequence_id" class="auto"><input v-model="more" type="checkbox" :value="s.sequence_id" @change="run(loadMore)"/>#{{ s.sequence_id }} · {{ s.source_key }}<small v-if="metas[s.sequence_id]">{{ metas[s.sequence_id].frames.length }} frames</small></label>
              <small>{{ whole ? 'All frames of each of these sequences go into one task.' : 'All frames of each of these sequences are used, '+chunk+' per task.' }}</small>
            </fieldset>
          </section>
          <section v-if="meta" class="panel">
            <h3>Label types and people</h3>
            <p>Each label type becomes its own task with its own people. Leave all three empty to assign it later.</p>
            <div class="kind-rows">
              <div v-for="(name,k) in KINDS" :key="k" class="kind-row" :class="{locked:blocked(k), picked:types.includes(String(k))}">
                <label class="kind"><input type="checkbox" v-model="types" :value="k" :disabled="!!blocked(k)"/><span>{{ name }}</span></label>
                <small v-if="blocked(k)">{{ blocked(k) }}</small>
                <small v-else-if="unfit(k)" role="alert">{{ unfit(k) }}</small>
                <template v-else-if="types.includes(String(k))">
                  <small v-if="k==='lane'">One task for all frames of the sequence.</small>
                  <small v-if="viewOnly.includes(String(k))">Opens in the 3D editor to look at. Drawing is not ready yet.</small>
                  <label v-for="r in roles" :key="r">{{ ROLES[r] }}
                    <select v-model="teams[k][r]"><option value="">Assign later</option>
                      <option v-for="u in members.filter(m=>m.active && m.role===r)" :key="u.user_id" :value="u.user_id" :disabled="roles.some(o=>o!==r && teams[k][o]===u.user_id)">{{ u.nickname || u.username }}</option>
                    </select>
                  </label>
                  <button v-if="types.length>1 && roles.every(r=>teams[k][r])" type="button" @click="types.forEach(o=>teams[o]={...teams[k]})">Use for all types</button>
                </template>
              </div>
            </div>
            <p v-if="!hasTeam(members)">The project does not have three people for the three roles yet. <router-link :to="link('members')">Add member</router-link></p>
            <p v-if="overlap.length" class="notice warn" role="status">These frames already have tasks of the same type: <span :title="overlap.map(t=>'#'+t.task_id+' ('+KINDS[t.kind]+', frames '+t.first_idx+'–'+t.last_idx+')').join(', ')">{{ few(overlap) }}</span>. Two people would label the same frames.</p>
          </section>
          <section v-if="meta" class="panel">
            <h3>Due date, priority and note</h3>
            <p>Optional. The people of these tasks see them on their My tasks page.</p>
            <div class="form-grid plan-fields">
              <label>Due date<input v-model="fresh.due_on" type="date"/></label>
              <label>Priority<select v-model="fresh.priority"><option v-for="(name,key) in PRIORITIES" :key="key" :value="key">{{ name }}</option></select></label>
              <label class="wide">Note<textarea v-model.trim="fresh.note" rows="2" maxlength="2000" placeholder="For example: label parked cars too"></textarea></label>
            </div>
          </section>
          <div v-if="meta" class="create-bar">
            <p v-if="unsaved" class="unsaved" role="status">Save or cancel your changes to the classes first.</p>
            <p v-else><strong>{{ count }} {{ count===1 ? 'task' : 'tasks' }}</strong> · {{ usable.map(k=>KINDS[k]).join(', ') || 'Choose a label type' }} · {{ more.length ? (more.length+1)+' sequences' : 'Frames '+first+'–'+last }}</p>
            <div class="actions">
              <router-link class="btn quiet" :to="link('tasks')">Cancel</router-link>
              <button class="primary" :disabled="!usable.length || unsaved || usable.some(unfit)">Create {{ count || '' }} {{ count===1 ? 'task' : 'tasks' }}</button>
            </div>
          </div>
        </form>

        <template v-if="tab==='tasks'">
          <section class="panel">
            <div class="work-row">
              <h2>Tasks</h2>
              <div class="actions">
                <button @click="run(refresh)">Refresh</button>
                <router-link v-if="gridTasks.length" class="btn quiet" :to="'/vam-tasks/grid?tasks='+gridTasks.join(',')">Labels by class ({{ gridTasks.length }})</router-link>
                <router-link class="btn primary" :class="{secondary:selected.length>0 || !!pending}" :to="link('create')">+ Create tasks</router-link>
              </div>
            </div>
          </section>
          <ReviewSample v-if="tasksRead" ref="samples" :project-id="id" :selected="chosenTasks" :lead="lead" @changed="run(refresh)" />
          <div class="work-area" :class="{split2:selected.length || free.length || pending}">
            <section ref="list" class="panel task-list-panel">
              <div class="chips" role="group" aria-label="Filter by state">
                <button :aria-pressed="!filter" @click="filter=''">All <b>{{ live.length }}</b></button>
                <template v-for="(name,key) in STATES" :key="key">
                  <button v-if="key!=='cancelled' || countOf(key) || filter===key" :aria-pressed="filter===key" :class="{faint:!countOf(key)}" @click="filter=String(key)">{{ name }} <b>{{ countOf(key) }}</b></button>
                </template>
              </div>
              <div class="filters">
                <label class="search">
                  <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="M15 15l6 6"/></svg>
                  <input v-model="query" type="search" placeholder="Search task number, sequence or person…" aria-label="Search tasks"/>
                </label>
                <select v-model="person" aria-label="Person"><option value="">Everyone</option>
                  <option v-for="p in holders" :key="p.id" :value="p.id">{{ p.name }} · {{ p.count }}</option>
                </select>
                <select v-model="kindFilter" aria-label="Label type"><option value="">All label types</option>
                  <option v-for="k in kindsHere" :key="k" :value="k">{{ KINDS[k] }}</option>
                </select>
                <button v-if="query || person || kindFilter" type="button" class="quiet" @click="query=person=kindFilter=''">Clear filters</button>
              </div>
              <div v-for="t in shown" class="line task-entry" :key="t.task_id">
                <input v-if="selectable(t)" type="checkbox" v-model="selected" :value="t.task_id" :aria-label="'Select task '+t.task_id"/>
                <div class="task-info"><span v-if="t.priority==='high'" class="mark-high" role="img" aria-label="High priority" title="High priority">↑</span><span v-else-if="t.priority==='low'" class="mark-low" role="img" aria-label="Low priority" title="Low priority">↓</span> <strong>{{ taskName(t) }}</strong><span v-if="away(t).length" class="pill rework" :title="'No longer has the role: '+away(t).map(r=>ROLES[r]).join(', ')+'. Use Change people.'">Needs people</span><span v-if="twins(t).length" class="pill rework" :title="'Labels the same frames as '+twins(t).map(o=>'#'+o.task_id).join(', ')">Overlaps {{ few(twins(t)) }}</span></div><span class="dot state" :class="t.state">{{ STATES[t.state] }}</span><span v-if="dueOf(t)" class="due" :class="'due-'+dueOf(t).level">{{ dueOf(t).text }}</span>
                <button v-if="!['unassigned','accepted','cancelled'].includes(t.state)" :aria-expanded="change?.task===t.task_id" :aria-label="'Change people of task '+t.task_id" @click="change?.task===t.task_id ? change=null : run(()=>openPeople(t))">Change people</button>
                <router-link class="btn quiet" :to="link('task/'+t.task_id)">Details</router-link>
                <small v-if="t.people?.annotator" class="owners">{{ roles.map(r=>ROLES[r]+': '+(t.people[r]?.nickname || 'nobody')).join(' · ') }}</small>
                <small v-if="t.progress || t.note" class="plan"><span :title="PROGRESS_HELP">{{ progressText(t) }}</span><span v-if="t.note" class="note-line" :title="t.note">Note: {{ t.note }}</span></small>
                <form v-if="change?.task===t.task_id" class="change-people" @submit.prevent="run(changePeople)">
                  <label v-for="r in roles" :key="r">{{ ROLES[r] }}
                    <select v-model="change.team[r]"><option value="">Choose a person</option>
                      <option v-for="u in members.filter(m=>m.active && m.role===r)" :key="u.user_id" :value="u.user_id" :disabled="roles.some(o=>o!==r && change.team[o]===u.user_id)">{{ u.nickname || u.username }}</option>
                    </select>
                  </label>
                  <label v-if="replacing" class="why">Reason<input v-model.trim="change.reason" required maxlength="500" placeholder="For example: assigned to the wrong person"/></label>
                  <div class="actions"><button class="primary secondary" :disabled="!!pending">Save people</button><button type="button" class="quiet" @click="change=null">Cancel</button></div>
                  <p v-if="change.editing" class="notice warn">{{ change.editing }} has this task open right now. Changes not saved yet will be lost.</p>
                </form>
              </div>
              <p v-if="tasks.length && !filtered.length" class="empty" v-show="!busy" role="status">No task matches the filters.</p>
              <p v-if="!tasks.length" class="empty" v-show="!busy" role="status">No tasks yet. Click Create tasks to start.</p>
              <footer v-if="filtered.length">
                <small aria-live="polite">{{ range }} tasks</small>
                <nav v-if="pageCount>1" class="pager" aria-label="Pages">
                  <button type="button" :disabled="page===1" @click="turn(-1)">Previous</button>
                  <span>Page {{ page }} of {{ pageCount }}</span>
                  <button type="button" :disabled="page===pageCount" @click="turn(1)">Next</button>
                </nav>
              </footer>
            </section>
            <section v-if="selected.length || free.length || pending" class="panel give">
              <h2>{{ selected.length ? selected.length+(selected.length===1?' task':' tasks')+' selected' : 'Assign tasks' }}</h2>
              <p v-if="hidden" class="notice warn">{{ hidden }} of them {{ hidden===1 ? 'is' : 'are' }} not in the list you see now.</p>
              <p v-if="!selected.length">Tick tasks in the list to assign, plan or cancel them together.</p>
              <div class="actions">
                <button v-if="choices.length && !allChosen" type="button" @click="selected=[...new Set([...selected,...choices.map(t=>t.task_id)])]">Select all {{ choices.length }} in the list</button>
                <button v-if="free.length && !selected.length && !['unassigned','cancelled'].includes(filter)" type="button" @click="selected=free.map(t=>t.task_id)">Select {{ free.length }} unassigned</button>
                <button v-if="selected.length" type="button" class="quiet" @click="selected=[]">Clear selection</button>
              </div>
              <template v-if="selected.length && filter==='cancelled'">
                <label>Reason<input v-model.trim="stopReason" maxlength="500" placeholder="For example: cancelled by mistake"/></label>
                <button type="button" :disabled="!stopReason" @click="run(()=>stopTasks('restore'))">Restore {{ selected.length }} {{ selected.length===1 ? 'task' : 'tasks' }}</button>
              </template>
              <template v-else-if="selected.length">
                <details class="fold" open>
                  <summary><h3>People</h3></summary>
                  <div class="stack">
                    <label v-for="r in roles" :key="r">{{ ROLES[r] }}
                      <select v-model="team[r]"><option value="">{{ someFree ? 'Choose a person' : 'Keep as it is' }}</option>
                        <option v-for="u in members.filter(m=>m.active && m.role===r)" :key="u.user_id" :value="u.user_id" :disabled="roles.some(o=>o!==r && team[o]===u.user_id)">{{ u.nickname || u.username }}</option>
                      </select>
                    </label>
                    <label v-if="someHeld">Reason for the change<input v-model.trim="moveReason" maxlength="500" placeholder="For example: away this week"/></label>
                    <button type="button" class="primary" :class="{secondary:!!pending}" :disabled="!!pending || !roles.some(r=>team[r]) || (someHeld && !moveReason)" @click="run(assign)">{{ someHeld ? 'Change people of' : 'Assign' }} {{ selected.length }} {{ selected.length===1 ? 'task' : 'tasks' }}</button>
                    <p v-if="!hasTeam(members)">The project does not have three people for the three roles yet. <router-link :to="link('members')">Add member</router-link></p>
                  </div>
                </details>
                <details class="fold">
                  <summary><h3>Due date, priority, note</h3></summary>
                  <div class="stack">
                    <label>Due date<input v-model="plan.due_on" type="date" :disabled="plan.noDue"/></label>
                    <label class="auto"><input v-model="plan.noDue" type="checkbox"/>Remove the due date</label>
                    <label>Priority<select v-model="plan.priority"><option value="">Keep as it is</option><option v-for="(name,key) in PRIORITIES" :key="key" :value="key">{{ name }}</option></select></label>
                    <label>Note<textarea v-model.trim="plan.note" rows="3" maxlength="2000" :disabled="plan.noNote" placeholder="Empty keeps the notes as they are"></textarea></label>
                    <label class="auto"><input v-model="plan.noNote" type="checkbox"/>Remove the notes</label>
                    <button type="button" :disabled="!(plan.due_on || plan.noDue || plan.priority || plan.note || plan.noNote)" @click="run(savePlan)">Save for {{ selected.length }} {{ selected.length===1 ? 'task' : 'tasks' }}</button>
                  </div>
                </details>
                <details class="fold">
                  <summary><h3>Cancel tasks</h3></summary>
                  <div class="stack">
                    <p>They leave everyone's list. Labels and history stay, and you can restore them.</p>
                    <label>Reason<input v-model.trim="stopReason" maxlength="500" placeholder="For example: created twice"/></label>
                    <button type="button" class="danger" :disabled="!stopReason" @click="run(()=>stopTasks('cancel'))">Cancel {{ selected.length }} {{ selected.length===1 ? 'task' : 'tasks' }}</button>
                  </div>
                </details>
              </template>
              <button v-if="pending" class="primary" @click="run(retry)">Send the unconfirmed request again</button>
            </section>
          </div>
        </template>

        <TrackLinks v-if="tab==='tracks'" :project-id="id"/>
        <WorkTime v-if="tab==='time'" :project-id="id"/>

        <section v-if="tab==='export'" class="panel export">
          <h2>Export</h2>
            <p>Choose accepted versions from the same sequence and class version.</p>
            <p v-if="!accepted.length" class="empty" v-show="!busy" role="status">No accepted tasks yet.</p>
            <div class="line" v-for="t in accepted" :key="t.task_id">
              <button @click="run(()=>snapshots(t))">{{ taskName(t) }} · Show versions</button>
              <label v-for="s in versions[t.task_id]" :key="s.snapshot_id">
                <input type="checkbox" :value="s.snapshot_id" v-model="chosen" @change="onlyOne(t,s)"/>
                Version {{ s.rev }} · {{ localTime(s.at) }}
              </label>
            </div>
            <div v-if="accepted.length" class="work-row decide">
              <p>{{ chosen.length ? chosen.length + ' versions selected.' : 'Open each task and tick the version to export.' }}</p>
              <button class="primary" :disabled="!chosen.length || exporting" @click="run(pack)">Export VAM package</button>
            </div>
            <p v-if="d.output">{{ progress(d.output) }}</p>
            <button v-if="d.output?.state==='done'" @click="run(download)">Download ZIP</button>
        </section>
        <KeepAlive><PackageImport v-if="tab==='export'" :key="id" :project-id="id" :imported="imported"/></KeepAlive>
        <button v-if="job && job.state!=='done'" @click="run(()=>poll(job))">Check progress</button>
      </fieldset>
    </div>
  </main>
</template>
<script lang="ts" setup>
import { Select as ASelect } from 'ant-design-vue';
import { ref, computed, nextTick, onMounted, onBeforeUnmount, watch } from 'vue';
import { onBeforeRouteLeave, onBeforeRouteUpdate, useRoute, useRouter } from 'vue-router';
import { vam, vamFile, vamMessage } from '../../../../shared/vam';
import { listTasks, viewOnly } from '../../../../shared/work';
import { hasTeam, progressOf, setupSteps } from '../../../../shared/flow';
import { ROLES, STATES, KINDS, localTime } from './names';
import { whoAmI } from './who';
import LabelsEditor from './LabelsEditor.vue';
import FrameTags from './FrameTags.vue';
import ReviewSample from './ReviewSample.vue';
import TrackLinks from './TrackLinks.vue';
import WorkTime from './WorkTime.vue';
import PackageImport from './PackageImport.vue';
import { PRIORITIES, PROGRESS_HELP, found, kept, progressText, usePages, dueOf } from './lists';
import { boundChoice, pages, prepareSequence } from './catalogue';
import { crumb } from './crumb';
import { GRID_KINDS } from './crops';
import './workspace.less';
import './manage.less';

const route=useRoute(), router=useRouter();
const id=Number(route.params.id), path='/projects/'+id;
crumb.value='';
const TABS:Record<string,string>={overview:'Overview',data:'Data',tasks:'Tasks',tracks:'Track links',time:'Working time',members:'Members',export:'Import and export'};
/** The tab is part of the address, so Back, reload and a shared link open the same place. */
const tab=computed(()=>{
  const name=String(route.params.tab || 'overview');
  return name==='classes' ? 'create' : name; // the attributes had a page of their own before
});
const link=(key:string)=>'/vam-projects/'+id+(key==='overview'?'':'/'+key);
const roles=['annotator','review1','review2'];
const project=ref<any>(), busy=ref(false), failed=ref(false), stopped=ref(false);
const notice=ref(''), results=ref<string[]>([]), noticeBox=ref<HTMLElement>();
const labels=ref<any>(), tagsForm=ref<any>(), tags=ref<any[]>([]);
const unsaved=computed(()=>!!(labels.value?.changed || tagsForm.value?.changed));
const leave=()=>!unsaved.value || confirm('Leave without saving the classes and attributes?');
onBeforeRouteUpdate(leave);
onBeforeRouteLeave(leave);
/** Reload and closing the tab ask as well. */
const closing=(e:BeforeUnloadEvent)=>{ if(unsaved.value){ e.preventDefault(); e.returnValue=''; } };
window.addEventListener('beforeunload',closing);
const members=ref<any[]>([]), users=ref<any[]>([]), member=ref<number>(), role=ref('annotator');
const datasets=ref<any[]>([]), classes=ref<any[]>([]);
const images=computed(()=>datasets.value.filter(s=>s.type==='IMAGE'));
const clouds=computed(()=>datasets.value.filter(s=>s.type==='LIDAR_FUSION'));
const d=ref<any>({image:0,lidar:0,version:'',frames:[],datasets:[],source:'',start:1000000,interval:100000});
const bound=computed(()=>!!d.value.datasets.length && d.value.datasets.every((s:any)=>s.bound));
/** What the server has of this project. It outlives the draft in this browser. */
const known=ref<{datasets:any[],sequences:any[]}>({datasets:[],sequences:[]});
const isBound=(dataset:number)=>known.value.datasets.some(s=>s.dataset_id===dataset);
// A bound dataset has its version already.
const locked=computed(()=>isBound(d.value.image) || isBound(d.value.lidar));
const meta=ref<any>(), sequence=ref<number>(), first=ref(0), last=ref(0), chunk=ref(1), types=ref<string[]>(['box2d']);
const hasCloud=computed(()=>!!meta.value && cloudy(meta.value));
const LIDAR=['box3d','points3d','lane'];
/** Tasks made by a try that did not finish, by sequence, type and frames */
const created=ref<Record<string,number>>({});
/**
 * A sequence has one HD Map task. A cancelled one counts, because it can be restored with its labels.
 * One made by a try that did not finish does not, so the next try goes on with the other sequences.
 */
const mapOf=(s:number)=>tasks.value.find(t=>t.kind==='lane' && t.sequence_id===s && (t.state==='cancelled' || !Object.values(created.value).includes(t.task_id)));
/** Why a label type cannot be chosen, or '' when it can. */
const blocked=(k:string|number)=>{
  if(LIDAR.includes(String(k)) && !hasCloud.value) return 'This sequence has no point cloud';
  const map=k==='lane' && meta.value && mapOf(meta.value.sequence_id);
  return map?'This sequence already has HD Map task #'+map.task_id+(map.state==='cancelled'?'. Restore it on the Tasks page':''):'';
};
const usable=computed(()=>types.value.filter(k=>!blocked(k)));
/** Other sequences that get the same tasks, each with all of its frames */
const more=ref<number[]>([]), metas=ref<Record<number,any>>({});
const whole=computed(()=>chunk.value>last.value-first.value);
const parts=computed(()=>meta.value?[{meta:meta.value,from:first.value,to:last.value,step:chunk.value},
  ...more.value.filter(s=>metas.value[s]).map(s=>{
    const m=metas.value[s], from=m.frames[0].frame, to=m.frames[m.frames.length-1].frame;
    return {meta:m,from,to,step:whole.value?to-from+1:chunk.value};
  })]:[]);
const cloudy=(m:any)=>m.frames.every((f:any)=>f.assets.some((a:any)=>a.asset_key==='cloud'));
/** Why a chosen label type does not fit one of the other sequences */
const unfit=(k:string|number)=>{
  if(!LIDAR.includes(String(k)) || !types.value.includes(String(k))) return '';
  const names=(list:any[])=>list.map(p=>'#'+p.meta.sequence_id).join(', ');
  const poor=parts.value.filter(p=>!cloudy(p.meta)), mapped=k==='lane'?parts.value.filter(p=>mapOf(p.meta.sequence_id)):[];
  return poor.length?'No point cloud in '+names(poor):mapped.length?'Already an HD Map task in '+names(mapped):'';
};
/** First and last frame of each task. A map belongs to the whole sequence, whatever range is chosen for the others. */
function spans(p:any,type:string):number[][]{
  if(type==='lane') return [[p.meta.frames[0].frame,p.meta.frames[p.meta.frames.length-1].frame]];
  const list:number[][]=[];
  // While a number is being typed it may be anything. create() says what is wrong with it.
  if(!(p.step>=1) || !(p.to-p.from<p.meta.frames.length)) return list;
  for(let n=p.from;n<=p.to;n+=p.step) list.push([n,Math.min(p.to,n+p.step-1)]);
  return list;
}
/** The tasks that Create makes, in the order of the list of types. Those already made by a try that did not finish are left out. */
const jobs=computed(()=>{
  const list:{meta:any,type:string,n:number,end:number,key:string}[]=[];
  for(const p of parts.value) for(const type of Object.keys(KINDS).filter(k=>usable.value.includes(k))) for(const [n,end] of spans(p,type)){
    const key=[p.meta.sequence_id,type,n,end].join('/');
    if(!created.value[key] || tasks.value.find(t=>t.task_id===created.value[key])?.state==='cancelled') list.push({meta:p.meta,type,n,end,key});
  }
  return list;
});
const count=computed(()=>jobs.value.length);
/** A task that may have been created although no answer came */
let unsure:any=null;
function settle(){
  const t=unsure && live.value.find(t=>t.sequence_id===unsure.sequence && t.kind===unsure.type && t.first_idx===unsure.n && t.last_idx===unsure.end && !unsure.known.has(t.task_id));
  if(t){ created.value[unsure.key]=t.task_id; unsure=null; }
  return !!t;
}
const fresh=ref({due_on:'',priority:'normal',note:''});
/** False until the list is here, so the first look does not name a wrong next step */
const tasksRead=ref(false);
const lead=ref(false), samples=ref<InstanceType<typeof ReviewSample>>();
const tasks=ref<any[]>([]), selected=ref<number[]>([]), team=ref<Record<string,number|string>>({annotator:'',review1:'',review2:''});
/** The people of each label type on the page for new tasks */
const teams=ref<Record<string,Record<string,number|string>>>(Object.fromEntries(Object.keys(KINDS).map(k=>[k,{annotator:'',review1:'',review2:''}])));
const free=computed(()=>tasks.value.filter(t=>t.state==='unassigned'));
const accepted=computed(()=>tasks.value.filter(t=>t.state==='accepted'));
const live=computed(()=>tasks.value.filter(t=>t.state!=='cancelled'));
const filter=ref(''), query=ref(''), person=ref<number|string>(''), kindFilter=ref(''), list=ref<HTMLElement>();
/** Everyone who holds a role in a task now, with the number of their tasks */
const holders=computed(()=>{
  const all=new Map<number,any>();
  for(const t of live.value) for(const u of Object.values<any>(t.people || {})){
    if(!all.has(u.user_id)) all.set(u.user_id,{id:u.user_id,name:u.nickname || 'User #'+u.user_id,count:0});
    all.get(u.user_id).count++;
  }
  return [...all.values()].sort((a,b)=>a.name.localeCompare(b.name));
});
const kindsHere=computed(()=>Object.keys(KINDS).filter(k=>tasks.value.some(t=>t.kind===k)));
const filtered=computed(()=>(filter.value?tasks.value.filter(t=>t.state===filter.value):live.value).filter(t=>
  (!kindFilter.value || t.kind===kindFilter.value) && (!person.value || Object.values<any>(t.people || {}).some(u=>u.user_id===person.value))
  && found(query.value,'#'+t.task_id,t.source_key,KINDS[t.kind],t.note || '',...Object.values<any>(t.people || {}).map(u=>u.nickname))));
const {wanted,pages:pageCount,page,shown,range}=usePages(filtered);
function turn(by:number){
  wanted.value=page.value+by;
  list.value?.scrollIntoView({block:'start'});
}
/** Cancelled tasks are chosen only among themselves, to restore them. An accepted task stays as it is. */
const selectable=(t:any)=>t.state!=='accepted' && (filter.value==='cancelled')===(t.state==='cancelled');
const choices=computed(()=>filtered.value.filter(selectable));
/** The grid shows images, so only ticked tasks on images, and 20 of them at most. */
const gridTasks=computed(()=>tasks.value.filter(t=>selected.value.includes(t.task_id) && GRID_KINDS.includes(t.kind)).map(t=>t.task_id).slice(0,20));
const chosenTasks=computed(()=>tasks.value.filter(t=>selected.value.includes(t.task_id)));
/** Chosen earlier, but left out by the filters now */
const hidden=computed(()=>chosenTasks.value.filter(t=>!filtered.value.includes(t)).length);
const allChosen=computed(()=>choices.value.every(t=>selected.value.includes(t.task_id)));
const someFree=computed(()=>chosenTasks.value.some(t=>t.state==='unassigned')), someHeld=computed(()=>chosenTasks.value.some(t=>roles.some(r=>t.people?.[r] && team.value[r] && Number(team.value[r])!==t.people[r].user_id)));
const moveReason=ref(''), stopReason=ref('');
const noPlan=()=>({due_on:'',noDue:false,priority:'',note:'',noNote:false}), plan=ref(noPlan());
/** What was filled in for some tasks must not reach the ones chosen next. */
watch(()=>selected.value.length,(n)=>{ if(!n){ plan.value=noPlan(); moveReason.value=stopReason.value=''; } });
kept('vam.project-tasks.'+id,{filter,query,kindFilter,wanted});
watch([filter,query,person,kindFilter],()=>{wanted.value=1});
watch(filter,(now,old)=>{ if(now==='cancelled' || old==='cancelled') selected.value=[]; });
const few=(all:any[])=>all.slice(0,3).map(t=>'#'+t.task_id).join(', ')+(all.length>3?' and '+(all.length-3)+' more':'');
const versions=ref<Record<number,any[]>>({}), chosen=ref<number[]>([]);
/** The task whose people are being changed */
const change=ref<any>();
const pending=ref<any>(), job=computed(()=>tab.value==='data'?d.value.registration:tab.value==='export'?d.value.output:null);
const ready=computed(()=>known.value.sequences.filter(s=>s.status==='ready'));
const countOf=(state:string|number)=>tasks.value.filter(t=>t.state===state).length;
/** One row for each person with all roles, people without a role left at the end */
const crew=computed(()=>{
  const all=new Map<number,any>();
  for(const u of members.value){
    if(!all.has(u.user_id)) all.set(u.user_id,{user_id:u.user_id,name:u.nickname || u.username,username:u.username,roles:[]});
    all.get(u.user_id).roles.push(u);
  }
  const idle=(p:any)=>Number(!p.roles.some((u:any)=>u.active));
  return [...all.values()].sort((a,b)=>idle(a)-idle(b));
});
const reopened=ref(false);
const setup=computed(()=>setupSteps(members.value,known.value,tasks.value)), nextStep=computed(()=>setup.value.find(s=>!s.done));
const exporting=computed(()=>d.value.output && !['done','failed'].includes(d.value.output.state));
// A person whose role was stopped must not stay chosen for the next assignment.
watch(members,()=>[team.value,...Object.values(teams.value)].forEach(t=>roles.forEach(r=>{ if(t[r] && !members.value.some(u=>u.user_id===t[r] && u.role===r && u.active)) t[r]=''; })));
let key='', disposed=false;
onBeforeUnmount(()=>{disposed=true;window.removeEventListener('beforeunload',closing)});
function persist() {
  if (!key || disposed) return;
  localStorage.setItem(key,JSON.stringify({draft:d.value,pending:pending.value}));
}
function failure(e:any) {
  failed.value=true;
  if ([401,403,423].includes(e.status)) stopped.value=true;
  notice.value=vamMessage(e)+(stopped.value?' Writing has stopped. Check your access and reload.':'');
}
let running:Promise<void>=Promise.resolve();
/** The message goes along to the next page, so loading that page does not clear it. */
let carry=false;
function run(action: () => Promise<void>) {
  if (!busy.value) running=perform(action);
  return running;
}
async function perform(action: () => Promise<void>) {
  busy.value=true;
  if(!carry){
    notice.value='';
    failed.value=false;
    results.value=[];
  }
  carry=false;
  try { await action(); persist(); }
  catch(e:any) {
    if (e.uncertain && action===register) await reconcile();
    else if (e.uncertain && action===pack) {
      notice.value='No confirmation was received. Check the progress with an administrator before you send again, to avoid duplicates.';
      failed.value=true;
    } else failure(e);
  }
  finally {
    busy.value=false;
    // The message is at the top, the button may be far below it.
    if(notice.value) nextTick(()=>noticeBox.value?.scrollIntoView?.({block:'nearest'}));
  }
}
/** A package also brings attributes and frame tags. */
async function imported(){
  while(busy.value) await running;
  if(!disposed) run(async()=>{
    const taxonomy=await vam('GET',path+'/classes');
    classes.value=taxonomy.classes;
    tags.value=taxonomy.tags || [];
    await refresh();
  });
}
async function refresh(){
  tasks.value=(await listTasks(true)).filter(t=>t.project_id===id);
  samples.value?.load();
  tasksRead.value=true;
  selected.value=selected.value.filter(i=>tasks.value.some(t=>t.task_id===i && selectable(t)));
  // A task that was reopened leaves the list of exports, so its versions must not stay chosen unseen.
  for(const key of Object.keys(versions.value)) if(!accepted.value.some(t=>t.task_id===Number(key))) delete versions.value[Number(key)];
  const offered=Object.values(versions.value).flat().map(s=>s.snapshot_id);
  chosen.value=chosen.value.filter(s=>offered.includes(s));
}
async function load() {
  if (tab.value==='members' && !users.value.length) users.value=await pages('user/list');
  if (tab.value==='data') {
    const free=await pages('dataset/findByPage');
    datasets.value=[...known.value.datasets.map(s=>({id:s.dataset_id,type:s.type,name:s.name+' · Attached'})),
      ...free.filter(s=>!isBound(s.id))];
  }
  if (!['members','data','tracks','time'].includes(tab.value)) await refresh();
  if (tab.value==='create' && ready.value.length) {
    if(!ready.value.some(s=>s.sequence_id===sequence.value)) sequence.value=ready.value[ready.value.length-1].sequence_id;
    if(meta.value?.sequence_id!==sequence.value) await loadSequence();
  }
  if (job.value && !['done','failed'].includes(job.value.state)) await poll(job.value);
}
/** A tab opened while something runs is loaded after it. */
watch(tab,async()=>{
  if(!project.value) return;
  await running;
  if(!disposed && !stopped.value) run(load);
});
function openTasks(state:string){
  filter.value=state;
  router.push(link('tasks'));
}
onMounted(()=>run(async()=>{
  const me=await whoAmI(true);
  const found=me.projects.find((p:any)=>p.project_id===id && p.roles.includes('manager'));
  if (!found) throw new Error('You do not manage this project.');
  lead.value=me.is_lead;
  const [people,taxonomy]=await Promise.all([vam('GET',path+'/members'),vam('GET',path+'/classes')]);
  members.value=people;
  classes.value=taxonomy.classes;
  tags.value=taxonomy.tags || [];
  const name='vam.project.v1.'+me.user_id+'.'+id;
  const saved=JSON.parse(localStorage.getItem(name)||'null');
  if(saved){
    d.value=saved.draft;
    pending.value=saved.pending;
    sequence.value=d.value.sequence;
  }
  await readKnown();
  await recover();
  key=name;
  project.value=found;
  crumb.value=found.name;
  await load();
}));
watch(d,()=>{try{persist()}catch{notice.value='The frame list could not be stored on this computer. Check the browser storage.';failed.value=true}},{deep:true});
async function add(){
  await vam('POST',path+'/members',{user_id:member.value,role:role.value,active:true});
  members.value=await vam('GET',path+'/members');
  notice.value='Members updated.';
}
async function setActive(u:any){
  const who=u.nickname || u.username;
  if(u.active){
    await refresh();
    const held=tasks.value.filter(t=>!['accepted','cancelled'].includes(t.state) && t.people?.[u.role]?.user_id===u.user_id);
    if(!confirm('Stop the role '+ROLES[u.role]+' of '+who+' in this project?'+(held.length?'\n\n'+held.length+' unfinished task(s) wait for them: '+few(held)+'. Give these to someone else afterwards.':''))) return;
  }
  await vam('POST',path+'/members',{user_id:u.user_id,role:u.role,active:!u.active});
  members.value=await vam('GET',path+'/members');
  notice.value=(u.active?'Stopped':'Restored')+' the role '+ROLES[u.role]+' of '+who+'.';
}
async function storeLabels(changes:{key:string,attributes:any[],base:any[],saved?:any[]}[]){
  let done=false;
  await run(async()=>{
    const saved:string[]=[], nameOf=(key:string)=>[...classes.value,...tags.value].find(c=>c.key===key)?.name || key;
    try {
      for(const c of changes){
        // The server refuses when the list is no longer the one this change started from.
        const {attributes}=await vam('PUT',path+'/classes/'+encodeURIComponent(c.key)+'/attributes',{attributes:c.attributes,base:c.base});
        c.saved=attributes;
        // Kept here as well, in case the list cannot be read again below.
        const updated=(all:any[])=>all.map(o=>o.key===c.key?{...o,attributes}:o);
        classes.value=updated(classes.value);
        tags.value=updated(tags.value);
        saved.push(nameOf(c.key));
      }
    } catch(e:any) {
      if(saved.length) results.value.push('Saved: '+saved.join(', '),'Not saved: '+changes.slice(saved.length).map(c=>nameOf(c.key)).join(', '));
      throw e;
    } finally { await vam('GET',path+'/classes').then(r=>{classes.value=r.classes;tags.value=r.tags || []},()=>{}); }
    notice.value='Saved for the whole project: '+saved.join(', ')+'. Annotators with a task open need to reload the page to see it.';
    done=true;
  });
  return done;
}
async function readKnown(){ known.value=await vam('GET',path+'/datasets'); }
/** Puts the draft right with the server, for example after a lost reply, in a new browser or on another computer. */
async function recover(){
  const draft=d.value;
  for(const ds of draft.datasets) ds.bound=isBound(ds.dataset_id);
  if(!known.value.datasets.length) return;
  if(!draft.frames.length) {
    if(!isBound(draft.image) && !isBound(draft.lidar)) Object.assign(draft,boundChoice(known.value.datasets));
  }
  try {
    takeVersion();
    // Without images only clouds are bound so far, and the person has to choose the images.
    if(draft.image && !draft.frames.length)
      Object.assign(draft,await prepareSequence(draft.image,draft.lidar,classes.value,known.value.datasets));
  } catch(e:any) { notice.value=vamMessage(e); failed.value=true; }
}
function takeVersion(){
  const versions=known.value.datasets.filter(s=>[d.value.image,d.value.lidar].includes(s.dataset_id)).map(s=>s.source_version);
  if(new Set(versions).size>1) throw new Error('The two attached datasets have different source versions, so they cannot form one sequence.');
  if(versions.length) d.value.version=versions[0];
}
function clearPreview(){d.value.frames=[];d.value.datasets=[]}
async function preview(){
  takeVersion();
  const info=await prepareSequence(d.value.image,d.value.lidar,classes.value,known.value.datasets);
  Object.assign(d.value,info);
  notice.value='Frames and files were read. Check the class matching before you attach.';
}
async function bind(){
  const draft=d.value;
  if (draft.datasets.some((s:any)=>s.classes.some((c:any)=>!c.key))) throw new Error('Match every class in each dataset.');
  if(!confirm('Attach the chosen datasets to project #'+id+'? After that, they can no longer be changed on the Datasets page.')) return;
  if(disposed)return;
  persist();
  try {
  for(const ds of draft.datasets){
    if(disposed) return;
    if (ds.bound) continue;
    await vam('POST',path+'/datasets',{dataset_id:ds.dataset_id,source_version:draft.version,
      classes:ds.classes.map(({class_id,key}:any)=>({class_id,key}))});
    ds.bound=true;
    persist();
    results.value.push('Attached dataset #'+ds.dataset_id);
  }
  } finally {
    // Also after a failure, because one attached dataset already sets the version of the other.
    await readKnown().catch(()=>{});
  }
  await readKnown();
}
function progress(j:any) {
  const state=j.state==='done'?'Done':j.state==='failed'?'Failed':j.state==='queued'?'Queued':'Working';
  return state+' · '+(j.progress || 0)+'% '+(j.errors || []).join(' · ');
}
async function poll(j:any) {
  for(let i=0;i<15 && !disposed;i++){
    const status=await vam('GET','/jobs/'+encodeURIComponent(j.id));
    if(status.project_id!==id) throw new Error('This job belongs to another project.');
    Object.assign(j,{state:status.state,progress:status.progress,errors:status.errors});
    persist();
    if(status.state==='done'){
      if(j.sequence){ d.value.sequence=sequence.value=j.sequence; await readKnown(); }
      return;
    }
    if(status.state==='failed' || status.errors?.length) return;
    await new Promise(resolve=>setTimeout(resolve,1500));
  }
}
function sameSequence(){
  return known.value.sequences.find(s=>s.status!=='failed' && s.source_key===d.value.source && s.dataset_version===d.value.version);
}
/** The reply to a registration was lost. The server knows if it took the request. */
async function reconcile(){
  failed.value=true;
  try { await readKnown(); }
  catch { notice.value='No confirmation was received and it could not be checked. Reload the page before you send again.'; return; }
  const found=sameSequence();
  failed.value=!found;
  notice.value=found ? 'The server has received sequence #'+found.sequence_id+'. No need to send again.' : 'The server has not received this sequence. You can send it again.';
  persist();
}
async function useSequence(s:any){
  d.value.sequence=sequence.value=s.sequence_id;
  await router.push(link('create'));
}
async function register(){
  const draft=d.value;
  await readKnown();
  takeVersion();
  const found=sameSequence();
  if(found) throw new Error('Source key '+draft.source+' is already registered as sequence #'+found.sequence_id+'.');
  const result=await vam('POST',path+'/sequences',{
    source_key:draft.source, dataset_version:draft.version, format:'xtreme1',
    frames:draft.frames.map((f:any,n:number)=>({...f,timestamp_us:draft.start+draft.interval*n}))
  });
  draft.registration={id:result.job_id,sequence:result.sequence_id,state:'queued'};
  persist();
  await poll(draft.registration);
  await readKnown();
}
async function loadSequence(){
  meta.value=null;
  const item=await vam('GET','/sequences/'+sequence.value+'/meta');
  if(item.project_id!==id || item.status!=='ready') throw new Error('The sequence is not ready or belongs to another project.');
  meta.value=item;
  d.value.sequence=item.sequence_id;
  first.value=item.frames[0].frame;
  last.value=item.frames[item.frames.length-1].frame;
  chunk.value=item.frames.length;
  types.value=types.value.filter(k=>!blocked(k));
  more.value=more.value.filter(s=>s!==item.sequence_id);
}
async function loadMore(){
  for(const s of more.value) if(!metas.value[s]) try {
    const item=await vam('GET','/sequences/'+s+'/meta');
    if(item.project_id!==id || item.status!=='ready') throw new Error('Sequence #'+s+' is not ready.');
    metas.value[s]=item;
  } catch(e){ more.value=more.value.filter(o=>o!==s); throw e; }
}
/** Tasks of the same sequence and label type that share frames */
const shares=(o:any,sequence_id:any,type:string,from:number,to:number)=>o.sequence_id===sequence_id && o.kind===type && o.first_idx<=to && o.last_idx>=from;
const overlap=computed(()=>live.value.filter(t=>parts.value.some(p=>types.value.some(k=>shares(t,p.meta.sequence_id,k,p.from,p.to)))));
/** Roles held by someone who has stopped that role, so nobody can do the work */
const away=(t:any)=>['unassigned','accepted','cancelled'].includes(t.state)?[]:roles.filter(r=>t.people?.[r] && !members.value.some(m=>m.active && m.role===r && m.user_id===t.people[r].user_id));
const twins=(t:any)=>t.state==='cancelled'?[]:live.value.filter(o=>o!==t && shares(o,t.sequence_id,t.kind,t.first_idx,t.last_idx));
async function create(){
  const made:{id:number,rev:number,kind:string}[]=[], missed=new Set<string>();
  let reason='';
  // In the order of the list, not the order they were ticked
  const picked=Object.keys(KINDS).filter(k=>types.value.includes(k)&&!blocked(k));
  if(unsaved.value) throw new Error('Save or cancel your changes to the classes first.');
  if(!picked.length) throw new Error('Choose at least one label type.');
  for(const k of picked) if(unfit(k)) throw new Error(unfit(k)+'. Untick '+KINDS[k]+' or that sequence.');
  const people=(k:string)=>roles.map(r=>teams.value[k][r]).filter(Boolean);
  for(const k of picked) if(people(k).length && new Set(people(k)).size!==3) throw new Error(KINDS[k]+' needs three different people, or none to assign it later.');
  if(pending.value && picked.some(k=>people(k).length)) throw new Error('An earlier assignment was not confirmed. Send it again on the Tasks page first.');
  if(!(chunk.value>=1)||!Number.isInteger(chunk.value)) throw new Error('Frames per task must be a whole number of 1 or more.');
  const frames=new Set(meta.value.frames.map((f:any)=>f.frame));
  if (first.value>last.value || last.value-first.value>=frames.size) throw new Error('Check the frame range.');
  for(let n=first.value;n<=last.value;n++) if (!frames.has(n)) throw new Error('Missing frame '+n);
  for(const p of parts.value.slice(1)){
    const there=new Set(p.meta.frames.map((f:any)=>f.frame));
    for(let n=p.from;n<=p.to;n++) if(!there.has(n)) throw new Error('Missing frame '+n+' in '+p.meta.source_key+'. Untick that sequence.');
  }
  if(unsure){ await refresh(); settle(); unsure=null; }
  const known=new Set(tasks.value.map(t=>t.task_id));
  // Kept as it is now, because the list gets shorter with each task that is made.
  const todo=jobs.value;
  if(!todo.length) throw new Error('All of these tasks were created already.');
  if(!confirm('Create '+todo.length+' task(s) for '+picked.map(k=>KINDS[k]).join(', ')+(more.value.length?' in '+(more.value.length+1)+' sequences?':' from frame '+first.value+' to '+last.value+'?')+(picked.some(k=>people(k).length)?'\n\nAssigned right away: '+picked.filter(k=>people(k).length).map(k=>KINDS[k]).join(', ')+'.':'')+(overlap.value.length?'\n\nWarning: '+few(overlap.value)+' already cover some of these frames.':'')))return;
  const several=parts.value.length>1, extra={due_on:fresh.value.due_on || null,priority:fresh.value.priority,note:fresh.value.note || null}, short=new Set<number>();
  for(const {meta:m,type,n,end,key} of todo){
    if(disposed) break;
    const what=KINDS[type]+(several?' · '+m.source_key:'')+' · Frames '+n+'–'+end;
    try{
      const t=await vam('POST','/tasks',{sequence_id:m.sequence_id,kind:type,first_idx:n,last_idx:end,...extra});
      made.push({id:t.task_id,rev:t.task_rev,kind:type});
      created.value[key]=t.task_id;
      results.value.push('Created #'+t.task_id+' · '+what);
    }catch(e:any){
      missed.add(type);
      short.add(m.sequence_id);
      reason=reason || vamMessage(e);
      results.value.push(what+' · '+vamMessage(e));
      if(e.uncertain){
        unsure={key,type,n,end,sequence:m.sequence_id,known};
        const there=await refresh().then(settle,()=>false);
        throw new Error('The connection was lost. '+(there?'The last task was created.':'The last task was not confirmed.')+' Click Create again to make the rest. The ones already created are left out, and tasks created so far are not assigned yet.');
      }
      if([401,403,423].includes(e.status))throw e;
    }
  }
  let given=0, refused=0;
  try {
    for(const t of made) if(people(t.kind).length && !disposed) (await give(t.id,t.rev,people(t.kind))) ? given++ : refused++;
  } finally { await refresh(); }
  const waiting=made.filter(t=>free.value.some(f=>f.task_id===t.id));
  // The same people get all selected tasks, so tasks of different types are not selected together.
  selected.value=new Set(waiting.map(t=>t.kind)).size===1 ? waiting.map(t=>t.id) : [];
  const summary=made.length+' task(s) created, '+given+' assigned.'+(refused?' '+refused+' could not be assigned.':'');
  failed.value=!!(missed.size || refused);
  if(missed.size){
    types.value=[...missed];
    more.value=more.value.filter(s=>short.has(s));
    notice.value=summary+' Not created for '+picked.filter(k=>missed.has(k)).map(k=>KINDS[k]).join(', ')+': '+reason;
  } else if(made.length){
    created.value={};
    fresh.value={due_on:'',priority:'normal',note:''};
    more.value=[];
    query.value=person.value=kindFilter.value='';
    filter.value=waiting.length?'unassigned':'';
    notice.value=summary+(waiting.length?' '+waiting.length+' still need people. Tick them below and assign.':' Annotators see them on their My tasks page.');
    carry=true;
    await router.push(link('tasks'));
  }
}
function taskName(t:any){return '#'+t.task_id+' · '+KINDS[t.kind]+' · '+t.source_key+' · Frames '+t.first_idx+'–'+t.last_idx}
/** Goes on with the other tasks when the server refuses one. */
async function each(done:string,send:Function){
  let sent=0, refused=0;
  try {
    for(const t of chosenTasks.value.slice()){
      if(disposed) break;
      if(await send(t)) sent++; else refused++;
    }
  } finally { await refresh(); }
  failed.value=!!refused;
  notice.value=sent+' task(s) '+done+'.'+(refused?' '+refused+' not. The reasons are listed below.':'');
  return !refused;
}
/** @returns false when the server refused, with the reason in the list of results */
async function post(t:any,action:string,body:any,done:string){
  try {
    await vam('POST','/tasks/'+t.task_id+'/'+action,body);
    results.value.push('#'+t.task_id+' · '+done);
    return true;
  } catch(e:any){
    results.value.push('#'+t.task_id+' · '+vamMessage(e));
    if(e.uncertain || [401,403,423].includes(e.status)) throw e;
    return false;
  }
}
const operation=()=>Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-');
const OPEN_WARNING='\n\nWhoever has one of them open now loses the changes not saved yet.';
/** Gives people to new tasks, or replaces some of them in tasks that have people already. */
async function assign(){
  const idsOf=(t:any)=>roles.map(r=>team.value[r] || t.people?.[r]?.user_id);
  for(const t of chosenTasks.value){
    const ids=idsOf(t);
    if(!ids.every(Boolean) || new Set(ids).size!==3) throw new Error('#'+t.task_id+' needs three different people. '+(t.state==='unassigned'?'Choose all three.':'One of them already has another role in it.'));
  }
  const same=(t:any)=>t.state!=='unassigned' && idsOf(t).every((u,n)=>u===t.people[roles[n]]?.user_id);
  if(chosenTasks.value.every(same)) throw new Error('These people already have the tasks.');
  const held=someHeld.value;
  if(!confirm((held?'Change the people of ':'Assign ')+selected.value.length+' task(s): '+few(chosenTasks.value)+(held?'?'+OPEN_WARNING:' to the three chosen members?')))return;
  const all=await each(held?'now have these people':'assigned',async t=>same(t) || give(t.task_id,t.task_rev,idsOf(t),moveReason.value || undefined));
  if(!all || pending.value) return;
  selected.value=[];
  moveReason.value='';
  if(!held){filter.value='';notice.value='Assignment finished. Annotators will see the tasks on their My tasks page.';}
}
async function savePlan(){
  const p=plan.value;
  const only=[...(p.noDue || p.due_on?['due_on']:[]),...(p.priority?['priority']:[]),...(p.noNote || p.note?['note']:[])];
  const all=await each('updated',t=>post(t,'plan',{due_on:p.noDue?null:p.due_on || null,priority:p.priority || null,note:p.noNote?null:p.note || null,only},'Updated'));
  if(all) plan.value=noPlan();
}
async function stopTasks(action:'cancel'|'restore'){
  if(!confirm((action==='cancel'?'Cancel ':'Restore ')+selected.value.length+' task(s): '+few(chosenTasks.value)+'?'+(action==='cancel'?OPEN_WARNING:''))) return;
  const done=action==='cancel'?'cancelled':'restored';
  if(await each(done,t=>post(t,action,{task_rev:t.task_rev,client_op:operation(),reason:stopReason.value},done))) stopReason.value='';
}
/**
 * @param ids annotator, reviewer 1 and reviewer 2
 * @param reason needed when the task already has people
 */
function give(task:number,task_rev:number,ids:(number|string)[],reason?:string){
  pending.value={task,body:{task_rev,client_op:operation(),
    annotator:ids[0],reviewer1:ids[1],reviewer2:ids[2],...(reason?{reason}:{})}};
  persist();
  return sendAssignment();
}
/** False when the server refused the assignment. */
async function sendAssignment(){
  const op=pending.value;
  try {
    await vam('POST','/tasks/'+op.task+'/assign',op.body);
    results.value.push('#'+op.task+' · Assigned');
    pending.value=null;
    return true;
  } catch(e:any){
    results.value.push('#'+op.task+' · '+vamMessage(e));
    if(!e.uncertain)pending.value=null;
    if(e.uncertain || [401,403,423].includes(e.status))throw e;
    return false;
  } finally { persist(); }
}
async function retry(){
  const current=await vam('GET','/tasks/'+pending.value.task);
  if(current.project_id!==id)throw new Error('Wrong project.');
  if(current.lease_owner && !confirm((current.lease_owner_name || 'Someone')+' has task #'+current.task_id+' open now, and changes not saved yet will be lost. Send the request again?')) return;
  await sendAssignment();
  await refresh();
}
async function openPeople(t:any){
  const detail=await vam('GET','/tasks/'+t.task_id);
  const held=(r:string)=>members.value.some(u=>u.active && u.role===r && u.user_id===detail.people[r]?.user_id) ? detail.people[r].user_id : '';
  change.value={task:t.task_id,rev:detail.task_rev,team:Object.fromEntries(roles.map(r=>[r,held(r)])),
    before:roles.map(r=>detail.people[r]?.user_id),reason:'',editing:detail.lease_owner ? detail.lease_owner_name || 'Someone' : ''};
}
const replacing=computed(()=>!!change.value && roles.some((r,n)=>change.value.before[n] && change.value.team[r]!==change.value.before[n]));
/** The server ends the edit lock of the person who had the task. Giving a task its first reviewers disturbs nobody. */
async function changePeople(){
  const {task,rev,team:to,before,reason,editing}=change.value, ids=roles.map(r=>to[r]);
  if(!ids.every(Boolean)||new Set(ids).size!==3) throw new Error('Choose three different members.');
  if(ids.every((u,n)=>u===before[n])) throw new Error('These people already have the task.');
  if(replacing.value && !confirm('Change the people of task #'+task+'?'+(editing?' '+editing+' has it open, and changes not saved yet will be lost.':OPEN_WARNING.replace('one of them','it')))) return;
  const saved=await give(task,rev,ids,replacing.value?reason:undefined);
  await refresh();
  if(saved){change.value=null;notice.value='The people of task #'+task+' were changed.';}
  else {failed.value=true;notice.value='The people of task #'+task+' were not changed. The reason is listed below.';}
}
/** A package holds one version of a task, so choosing another one replaces it. */
function onlyOne(t:any,s:any){
  if(chosen.value.includes(s.snapshot_id)) chosen.value=chosen.value.filter(i=>i===s.snapshot_id || !versions.value[t.task_id].some(o=>o.snapshot_id===i));
}
async function snapshots(t:any){
  versions.value[t.task_id]=await vam('GET','/tasks/'+t.task_id+'/snapshots');
}
async function pack(){
  const result=await vam('POST',path+'/exports',{snapshot_ids:chosen.value,format:'vam'});
  d.value.output={id:result.job_id,state:'queued'};
  persist();
  await poll(d.value.output);
}
async function download(){
  const file=await vamFile('/jobs/'+encodeURIComponent(d.value.output.id)+'/file');
  const a=document.createElement('a');
  a.href=URL.createObjectURL(file);
  a.download='VAM-'+id+'.zip';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
</script>
