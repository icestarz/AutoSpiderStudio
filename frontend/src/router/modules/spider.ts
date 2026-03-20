import { AppRouteRecord } from '@/types/router'

export const spiderRoutes: AppRouteRecord = {
  name: 'Spider',
  path: '/spider',
  component: '/index/index',
  redirect: '/spider/tasks',
  meta: {
    title: 'menus.spider.title',
    icon: 'ri:spider-line',
    roles: ['R_SUPER', 'R_ADMIN']
  },
  children: [
    {
      path: 'library',
      name: 'SpiderLibrary',
      component: '/spider/library',
      meta: {
        title: 'menus.spider.preview',
        icon: 'ri:stack-line',
        keepAlive: true
      }
    },
    {
      path: 'library-manage',
      name: 'SpiderLibraryManage',
      component: '/spider/library-manage',
      meta: {
        title: 'menus.spider.library',
        icon: 'ri:settings-3-line',
        keepAlive: true
      }
    },
    {
      path: 'design',
      name: 'SpiderDesign',
      component: '/spider/editor',
      meta: {
        title: 'menus.spider.design',
        icon: 'ri:flow-chart',
        keepAlive: true
      }
    },
    {
      path: 'tasks',
      name: 'SpiderTasks',
      component: '/spider/tasks',
      meta: {
        title: 'menus.spider.tasks',
        icon: 'ri:list-check-2',
        keepAlive: true
      }
    },
    {
      path: 'editor/:id?',
      name: 'SpiderEditor',
      component: '/spider/editor',
      meta: {
        title: 'menus.spider.design',
        icon: 'ri-flow-chart',
        isHide: true,
        activePath: '/spider/tasks'
      }
    }
  ]
}
