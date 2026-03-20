PLUGIN_META = {
    "type": "js_title_reader",
    "label": "JS 标题读取示例",
    "icon": "ri:article-line",
    "color": "#8b5cf6",
    "category": "custom",
    "description": "示例 JS 插件：读取当前页面标题，并拼接用户输入的关键词。",
    "engine": "js",
    "code": "(params, context) => ({ title: document.title, keyword: params.keyword || '' })",
    "fields": [
        {
            "key": "keyword",
            "label": "关键词",
            "component": "input",
            "fieldType": "value",
            "help": "输入一个关键词，插件会把它和当前页面标题一起返回。",
            "placeholder": "输入一个关键词用于演示",
            "defaultValue": ""
        }
    ],
    "defaults": {}
}
