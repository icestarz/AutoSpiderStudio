/**
 * 快速入口配置
 * 包含：应用列表、快速链接等配置
 */
import type { FastEnterConfig } from '@/types/config'

const fastEnterConfig: FastEnterConfig = {
  // 显示条件（屏幕宽度）
  minWidth: 1200,
  // 应用列表
  applications: [
    {
      name: '任务列表',
      description: '查看、运行和调度全部采集任务',
      icon: 'ri:list-check-2',
      iconColor: '#0f766e',
      enabled: true,
      order: 1,
      routeName: 'SpiderTasks'
    },
    {
      name: '流程设计',
      description: '进入可视化画布编排抓取流程',
      icon: 'ri:flow-chart',
      iconColor: '#2563eb',
      enabled: true,
      order: 2,
      routeName: 'SpiderDesign'
    },
    {
      name: '节点库预览',
      description: '查看当前可用的系统节点与插件节点',
      icon: 'ri:stack-line',
      iconColor: '#d97706',
      enabled: true,
      order: 3,
      routeName: 'SpiderLibrary'
    },
    {
      name: '节点库管理',
      description: '维护自定义节点和插件节点配置',
      icon: 'ri:settings-3-line',
      iconColor: '#7c3aed',
      enabled: true,
      order: 4,
      routeName: 'SpiderLibraryManage'
    }
  ],
  // 快速链接
  quickLinks: [
    {
      name: '打开任务台',
      enabled: true,
      order: 1,
      routeName: 'SpiderTasks'
    },
    {
      name: '新建流程',
      enabled: true,
      order: 2,
      routeName: 'SpiderDesign'
    },
    {
      name: '查看节点预览',
      enabled: true,
      order: 3,
      routeName: 'SpiderLibrary'
    },
    {
      name: '管理节点库',
      enabled: true,
      order: 4,
      routeName: 'SpiderLibraryManage'
    }
  ]
}

export default Object.freeze(fastEnterConfig)
