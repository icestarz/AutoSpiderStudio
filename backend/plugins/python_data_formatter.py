PLUGIN_META = {
    "type": "python_data_formatter",
    "label": "Python 数据整理示例",
    "icon": "ri:file-code-line",
    "color": "#0f766e",
    "category": "custom",
    "description": "示例 Python 插件：根据用户输入生成一份结构化数据摘要。",
    "engine": "python",
    "code": """
def run(params, context):
    source_text = params.get('sourceText', '')
    tags = [item.strip() for item in str(params.get('tags', '')).split(',') if item.strip()]
    return {
        'title': params.get('title', ''),
        'sourceText': source_text,
        'length': len(source_text),
        'tags': tags,
        'tagCount': len(tags),
        'contextKeys': list(context.keys())[:10]
    }
""",
    "fields": [
        {
            "key": "title",
            "label": "标题",
            "component": "input",
            "fieldType": "value",
            "help": "整理结果时使用的标题字段。",
            "placeholder": "请输入标题",
            "defaultValue": ""
        },
        {
            "key": "sourceText",
            "label": "原始文本",
            "component": "textarea",
            "fieldType": "value",
            "help": "将被 Python 插件统计长度并原样返回。",
            "rows": 5,
            "placeholder": "请输入一段文本",
            "defaultValue": ""
        },
        {
            "key": "tags",
            "label": "标签",
            "component": "input",
            "fieldType": "value",
            "help": "多个标签使用英文逗号分隔，插件会自动拆分成数组。",
            "placeholder": "多个标签用英文逗号分隔",
            "defaultValue": ""
        }
    ],
    "defaults": {}
}
