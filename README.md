# AutoSpider Studio

<p align="center">
  <img alt="Vue" src="https://img.shields.io/badge/Vue-3-42b883?style=for-the-badge&logo=vue.js&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white">
  <img alt="Playwright" src="https://img.shields.io/badge/Playwright-Crawler-2EAD33?style=for-the-badge&logo=playwright&logoColor=white">
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-Frontend-3178C6?style=for-the-badge&logo=typescript&logoColor=white">
  <img alt="MIT" src="https://img.shields.io/badge/License-MIT-111827?style=for-the-badge">
</p>

<p align="center">
  <strong>一个面向浏览器自动化、可视化数据采集与定时任务编排的开源爬虫工作台。</strong>
</p>

AutoSpider Studio 是一个开源的可视化爬虫平台，用来构建浏览器采集、数据提取、分页流程、详情页流程与定时数据管道。

它将现代化的流程编辑器与基于 Playwright 的执行引擎结合在一起，让复杂的采集任务更容易设计、调试、复用与扩展。

## 项目预览

![图片](docs/images/1.png)

![图片](docs/images/2.png)

![图片](docs/images/3.png)


## 项目亮点

- 基于 `Vue Flow` 的可视化流程编排
- 基于 `Playwright` 的浏览器采集能力
- 支持 `Python` 和 `JavaScript` 的插件化节点体系
- 内置任务管理、定时调度与执行能力
- 支持结构化数据提取与多目标存储
- 适用于列表页、详情页、分页采集等典型业务场景

## 技术栈

### 前端

- `Vue 3`
- `Vite`
- `TypeScript`
- `Element Plus`
- `Vue Flow`
- `Art Design Pro`

### 后端

- `FastAPI`
- `SQLAlchemy`
- `SQLite`
- `APScheduler`
- `Playwright`

## 核心能力

### 可视化流程设计

- 拖拽式爬虫流程编排
- 节点参数配置面板与字段化表单输入
- 基于连线的执行顺序组织与画布编辑
- 支持引用上游节点输出、全局变量与运行时上下文

### 采集执行引擎

- HTTP 请求流程
- 浏览器页面采集与动态渲染
- 基于 CSS / XPath 的结构化数据提取
- 列表页分页循环能力
- 列表到详情页的详情循环能力
- 支持截图留痕，方便调试与排查

### 存储与输出

- 文件导出：`JSON`、`TXT`、`CSV`、`Excel`
- 数据库存储与字段映射
- 行结构化提取结果输出
- 支持多页采集结果追加与合并

### 可扩展性

- 自定义插件节点存放于 `backend/plugins/`
- 前端基于元数据渲染节点配置界面
- 后端支持 `Python` 与 `JavaScript` 插件执行
- 适合沉淀团队内部节点库与行业专用节点能力

## 为什么选择 AutoSpider Studio

- 用可视化流程替代冗长而脆弱的脚本维护方式
- 在同一套引擎里处理分页、详情页跳转与浏览器渲染
- 通过插件节点复用通用采集逻辑与业务能力
- 从本地调试到定时执行，保持同一套工作流模型
- 明确前端编辑与后端执行边界，便于扩展与协作

## 系统架构

```text
可视化编辑器 (Vue 3 + Vue Flow)
        |
        |  /spider-api
        v
FastAPI 任务服务
        |
        +--> 流程执行器
        |      +--> 内置节点
        |      +--> 插件节点 (Python / JavaScript)
        |      +--> Playwright 浏览器引擎
        |
        +--> 调度器
        +--> SQLite / 文件导出存储
```

## 项目结构

```text
.
├── frontend/                  # Vue 3 可视化前端
│   ├── src/
│   │   ├── api/               # 爬虫与插件接口
│   │   ├── router/            # 路由模块
│   │   ├── types/             # TypeScript 类型定义
│   │   └── views/spider/      # 任务台、流程设计、节点库
│   └── package.json
├── backend/                   # FastAPI 爬虫后端
│   ├── api/                   # REST API
│   ├── core/                  # 数据库与调度基础设施
│   ├── models/                # 数据模型
│   ├── plugins/               # 自定义插件节点
│   ├── schemas/               # 请求与响应模型
│   ├── services/              # 任务与执行服务
│   ├── workers/               # 流程执行器与节点注册器
│   └── main.py                # FastAPI 启动入口
├── start.bat
└── start.sh
```

## 快速开始

### 1. 启动后端

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

默认情况下，前端会在本地运行，并通过代理将爬虫相关接口转发到 FastAPI 后端。

## 典型使用场景

- 新闻、公告、文章类列表-详情采集
- 公共信息与通知栏目监控
- 电商商品列表采集与字段抽取
- 定时网页巡检与数据更新任务
- 通过自定义节点沉淀团队内部采集能力

## 产品方向

AutoSpider Studio 围绕四个核心原则构建：

- `可视化`：复杂采集流程应当一眼可理解
- `稳定性`：动态页面、分页流程与详情流程应被优先支持
- `可扩展`：团队应能快速扩展自己的节点能力
- `实用性`：从原型验证到定时执行，工作流模型保持一致

## 规划路线

- 更丰富的节点生态
- 更完善的调度与可观测能力
- 更强的执行回放与调试视图
- 更多存储连接器与输出目标
- 面向团队协作的节点与流程管理能力

## License

MIT
