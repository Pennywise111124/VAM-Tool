import type { AppRouteModule } from '/@/router/types';

import { LAYOUT } from '/@/router/constant';
import { RouteEnum } from '/@/enums/routeEnum';

const tasks: AppRouteModule = {
  path: RouteEnum.VAM_TASKS,
  name: 'VamTasks',
  component: LAYOUT,
  redirect: `${RouteEnum.VAM_TASKS}/mine`,
  meta: { hideChildrenInMenu: true, icon: 'annotated|svg', title: 'My tasks', orderNo: 4 },
  children: [
    {
      path: 'mine',
      name: 'VamMyTasks',
      component: () => import('/@/views/vam/MyTasks.vue'),
      meta: { title: 'My tasks', hideMenu: true, ignoreKeepAlive: true },
    },
    {
      path: 'grid',
      name: 'VamLabelGrid',
      component: () => import('/@/views/vam/LabelGrid.vue'),
      meta: { title: 'Labels by class', hideMenu: true, ignoreKeepAlive: true, currentActiveMenu: `${RouteEnum.VAM_TASKS}/mine` },
    },
    {
      path: ':id(\\d+)',
      name: 'VamTaskReview',
      component: () => import('/@/views/vam/TaskReview.vue'),
      meta: { title: 'Task', hideMenu: true, named: true, ignoreKeepAlive: true, currentActiveMenu: `${RouteEnum.VAM_TASKS}/mine` },
    },
    {
      // Address before projects had their own page
      path: 'project/:id(\\d+)',
      name: 'VamOldProject',
      component: () => import('/@/views/vam/Project.vue'),
      beforeEnter: (to) => ({ path: `${RouteEnum.VAM_PROJECTS}/${to.params.id}`, replace: true }),
      meta: { title: 'Projects', hideMenu: true, ignoreKeepAlive: true },
    },
  ],
};

const projects: AppRouteModule = {
  path: RouteEnum.VAM_PROJECTS,
  name: 'VamProjects',
  component: LAYOUT,
  redirect: `${RouteEnum.VAM_PROJECTS}/list`,
  meta: { hideChildrenInMenu: true, icon: 'vam-project|svg', title: 'Projects', orderNo: 5, need: 'manages' },
  children: [
    {
      path: 'list',
      name: 'VamProjectList',
      component: () => import('/@/views/vam/Projects.vue'),
      meta: { title: 'Projects', hideMenu: true, ignoreKeepAlive: true },
    },
    {
      // The same page as in My tasks, opened by a manager from the project, so the menu stays on Projects
      path: ':project(\\d+)/task/:id(\\d+)',
      name: 'VamProjectTask',
      component: () => import('/@/views/vam/TaskReview.vue'),
      meta: { title: 'Task', hideMenu: true, named: true, ignoreKeepAlive: true, currentActiveMenu: `${RouteEnum.VAM_PROJECTS}/list` },
    },
    {
      path: ':id(\\d+)/:tab(data|classes|create|tasks|tracks|time|members|export)?',
      name: 'VamProject',
      component: () => import('/@/views/vam/Project.vue'),
      meta: { title: 'Projects', hideMenu: true, ignoreKeepAlive: true, tabbed: true, named: true, currentActiveMenu: `${RouteEnum.VAM_PROJECTS}/list` },
    },
  ],
};

const accounts: AppRouteModule = {
  path: RouteEnum.VAM_ACCOUNTS,
  name: 'VamAccounts',
  component: LAYOUT,
  redirect: `${RouteEnum.VAM_ACCOUNTS}/list`,
  meta: { hideChildrenInMenu: true, icon: 'member|svg', title: 'Accounts', orderNo: 8, need: 'lead' },
  children: [
    {
      path: 'list',
      name: 'VamAccountList',
      component: () => import('/@/views/vam/Accounts.vue'),
      meta: { title: 'Accounts', hideMenu: true, ignoreKeepAlive: true },
    },
  ],
};

export default [tasks, projects, accounts];
