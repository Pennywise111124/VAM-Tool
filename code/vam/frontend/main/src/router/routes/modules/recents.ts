import type { AppRouteModule } from '/@/router/types';

import { LAYOUT } from '/@/router/constant';

import { RouteEnum } from '/@/enums/routeEnum';
import { whoAmI } from '/@/views/vam/who';
import { homeOf } from '../../../../../shared/flow';

const recents: AppRouteModule = {
  path: RouteEnum.RECENTS,
  name: 'Home',
  component: LAYOUT,
  redirect: `${RouteEnum.RECENTS}/index`,
  meta: {
    hideChildrenInMenu: true,
    icon: 'home|svg',
    title: 'Home',
    orderNo: 0,
    hideMenu: true,
  },
  children: [
    {
      path: 'index',
      name: 'RecentsPage',
      component: () => import('/@/views/recents/recents/index.vue'),
      // The first page depends on what the person does in VAM.
      beforeEnter: async () => ({ path: await whoAmI(true).then(homeOf, () => '/vam-tasks/mine'), replace: true }),
      meta: {
        title: 'Home',
        ignoreKeepAlive: true,
        hideMenu: true,
      },
    },
  ],
};

export default recents;
