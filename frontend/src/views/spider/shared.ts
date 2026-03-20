import type { SpiderNodeCategory, SpiderNodeMeta } from '@/types/spider'

export const SPIDER_NODE_CATEGORIES: SpiderNodeCategory[] = [
  {
    key: 'source',
    label: '采集输入',
    icon: 'ri:radar-line',
    description: '负责发起请求、打开页面和接收原始数据。'
  },
  {
    key: 'browser',
    label: '浏览器交互',
    icon: 'ri:mouse-line',
    description: '负责点击、输入、等待等页面自动化操作。'
  },
  {
    key: 'process',
    label: '数据处理',
    icon: 'ri:filter-3-line',
    description: '负责解析、提取、转换和执行脚本。'
  },
  {
    key: 'control',
    label: '流程控制',
    icon: 'ri:git-branch-line',
    description: '负责判断、循环等流程编排逻辑。'
  },
  {
    key: 'output',
    label: '输出记录',
    icon: 'ri:database-2-line',
    description: '负责保存结果和记录调试日志。'
  },
  {
    key: 'custom',
    label: '自定义节点',
    icon: 'ri:shapes-line',
    description: '用户自己定义并维护的业务节点。'
  }
]

export const SPIDER_NODE_LIST: SpiderNodeMeta[] = [
  {
    type: 'http_request',
    label: 'HTTP 请求',
    icon: 'ri:global-line',
    color: '#2563eb',
    category: 'source',
    description: '发起接口请求，获取 HTML 或 JSON 数据。',
    defaults: { url: '', method: 'GET', headers: {}, body: '' }
  },
  {
    type: 'page_crawl',
    label: '页面采集',
    icon: 'ri:chrome-line',
    color: '#16a34a',
    category: 'source',
    description: '使用 Playwright 打开页面并等待内容渲染。',
    defaults: { url: '', waitSelector: '', waitTime: 0, waitForLoad: 'networkidle', showBrowser: true, slowMo: 0 }
  },
  {
    type: 'data_extract',
    label: '数据提取',
    icon: 'ri:file-search-line',
    color: '#d97706',
    category: 'process',
    description: '从 HTML 中使用 CSS/XPath 提取字段。',
    defaults: { selectors: [{ name: 'title', expr: 'title', type: 'css' }] }
  },
  {
    type: 'json_parse',
    label: 'JSON 解析',
    icon: 'ri:braces-line',
    color: '#0f766e',
    category: 'process',
    description: '把上一步返回的 JSON 字符串转成结构化数据。',
    defaults: { source: 'last_body', jsonString: '' }
  },
  {
    type: 'js_execute',
    label: 'JS 执行',
    icon: 'ri:code-s-slash-line',
    color: '#6b7280',
    category: 'process',
    description: '在浏览器上下文执行自定义 JavaScript。',
    defaults: { code: '() => document.title' }
  },
  {
    type: 'if_condition',
    label: '条件判断',
    icon: 'ri:git-branch-line',
    color: '#dc2626',
    category: 'control',
    description: '根据表达式结果控制流程是否继续。',
    defaults: { condition: 'node_1?.status === 200' }
  },
  {
    type: 'for_each',
    label: '循环',
    icon: 'ri:loop-left-line',
    color: '#7c3aed',
    category: 'control',
    description: '遍历数组并把当前项注入上下文。',
    defaults: { items: 'node_1.json.list', varName: 'item' }
  },
  {
    type: 'pagination_loop',
    label: '分页循环',
    icon: 'ri:pages-line',
    color: '#7c3aed',
    category: 'control',
    description: '自动点击下一页并重复执行提取与保存。',
    defaults: {
      nextSelector: '.pagination-next',
      disabledNextSelector: '.pagination-next.disabled',
      maxPages: 10,
      startPage: 1,
      stopWhenMissing: true,
      stopWhenDisabled: true,
      waitType: 'selector',
      waitValue: '.list-item',
      waitTimeout: 8000,
      stopCondition: '',
      captureEachPage: false,
      captureTiming: 'after_extract',
      captureSelector: '',
      ensureNextVisible: true,
      ensureNextEnabled: false,
      subflowNodeIds: [],
      extractNodeId: '',
      storeNodeId: ''
    }
  },
  {
    type: 'detail_loop',
    label: '详情循环',
    icon: 'ri:file-search-line',
    color: '#0f766e',
    category: 'control',
    description: '按列表里的详情链接逐条进入详情页采集，再返回列表。',
    defaults: {
      sourceNodeId: '',
      urlField: 'detail_url',
      waitSelector: '.article, .detail-content',
      waitTimeout: 8000,
      detailExtractNodeId: '',
      detailStoreNodeId: '',
      backToList: true
    }
  },
  {
    type: 'browser_click',
    label: '浏览器点击',
    icon: 'ri:cursor-line',
    color: '#0891b2',
    category: 'browser',
    description: '点击页面元素，适合翻页、展开等交互。',
    defaults: { selector: '', button: 'left', timeout: 5000 }
  },
  {
    type: 'browser_input',
    label: '浏览器输入',
    icon: 'ri:keyboard-line',
    color: '#4f46e5',
    category: 'browser',
    description: '向输入框填值，可选回车提交。',
    defaults: { selector: '', value: '', pressEnter: false, clearFirst: true }
  },
  {
    type: 'browser_wait',
    label: '浏览器等待',
    icon: 'ri:timer-line',
    color: '#475569',
    category: 'browser',
    description: '等待选择器、函数、导航或固定时长。',
    defaults: { type: 'selector', value: '', timeout: 5000 }
  },
  {
    type: 'browser_screenshot',
    label: '截取浏览器画面',
    icon: 'ri:image-circle-line',
    color: '#db2777',
    category: 'browser',
    description: '对当前浏览器页面或指定元素进行截图。',
    defaults: { fullPage: true, selector: '' }
  },
  {
    type: 'data_store',
    label: '数据存储',
    icon: 'ri:database-2-line',
    color: '#0284c7',
    category: 'output',
    description: '把当前结果保存为文本、Excel，或写入本地数据库。',
    defaults: {
      collection: 'default',
      dataKey: '',
      storageType: 'text',
      textFormat: 'json',
      fileName: '',
      outputDir: './data/exports',
      dbType: 'sqlite',
      databaseAddress: './data/autospider_outputs.db',
      host: '127.0.0.1',
      port: '',
      databaseName: 'autospider',
      username: '',
      password: '',
      tableName: 'default',
      columnMappings: [{ sourceKey: '', columnName: '' }]
    }
  },
  {
    type: 'log',
    label: '日志',
    icon: 'ri:file-list-3-line',
    color: '#92400e',
    category: 'output',
    description: '输出流程日志，便于调试节点上下文。',
    defaults: { message: '当前节点执行完成', level: 'info' }
  }
]

export const SPIDER_NODE_MAP = Object.fromEntries(
  SPIDER_NODE_LIST.map((item) => [item.type, item])
)

export const SPIDER_NODE_GROUPS = SPIDER_NODE_CATEGORIES.map((category) => ({
  ...category,
  items: SPIDER_NODE_LIST.filter((item) => item.category === category.key)
}))

export function getAllSpiderNodeList(pluginNodes: SpiderNodeMeta[] = []) {
  return [...pluginNodes, ...SPIDER_NODE_LIST]
}

export function getAllSpiderNodeMap(pluginNodes: SpiderNodeMeta[] = []) {
  return Object.fromEntries(getAllSpiderNodeList(pluginNodes).map((item) => [item.type, item])) as Record<string, SpiderNodeMeta>
}

export function getAllSpiderNodeGroups(pluginNodes: SpiderNodeMeta[] = []) {
  const allNodes = getAllSpiderNodeList(pluginNodes)
  return SPIDER_NODE_CATEGORIES.map((category) => ({
    ...category,
    items: allNodes.filter((item) => item.category === category.key)
  })).filter((group) => group.items.length > 0)
}
