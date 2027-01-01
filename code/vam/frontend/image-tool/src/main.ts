import { init } from './base';

import App from './App.vue';
// import { router } from './router';

// Labels are only drawn in a task. The address is read as in useQuery. One without a task goes to the list of tasks.
if (new URLSearchParams(location.href.split('?').pop()).has('vamTaskId')) init(App);
else location.replace('/#/vam-tasks/mine');
