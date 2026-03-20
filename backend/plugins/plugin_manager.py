from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
import importlib.util
import inspect
import json
import re
import sys

from workers.node_registry import NODE_REGISTRY

PLUGINS_DIR = Path(__file__).resolve().parent
PLUGIN_PREFIX = "plugin_"
PLUGIN_META_REGISTRY: Dict[str, Dict[str, Any]] = {}
PLUGIN_SOURCE_REGISTRY: Dict[str, str] = {}


def _normalize_meta(meta: Dict[str, Any]) -> Dict[str, Any]:
    engine = meta.get("engine") or "js"
    return {
        "type": meta.get("type", ""),
        "label": meta.get("label", ""),
        "icon": meta.get("icon", "ri:shapes-line"),
        "color": meta.get("color", "#0ea5e9"),
        "category": meta.get("category", "custom"),
        "description": meta.get("description", ""),
        "engine": engine,
        "code": meta.get("code", ""),
        "fields": meta.get("fields", []),
        "defaults": meta.get("defaults", {}),
    }


async def _call_handler(handler, params, context):
    result = handler(params, context)
    if inspect.isawaitable(result):
        return await result
    return result


async def _execute_js_plugin(meta: Dict[str, Any], params: Dict[str, Any], context):
    if not context.page:
        return {"error": "JS 插件需要浏览器页面上下文，请先执行页面采集节点。"}

    code = meta.get("code", "")
    if not code:
        return {"error": "JS 插件缺少执行代码。"}

    payload = {
        **meta.get("defaults", {}),
        **params,
    }

    result = await context.page.evaluate(
        """
        async ({ code, params, contextData }) => {
          const fn = eval(code)
          if (typeof fn !== 'function') {
            throw new Error('JS 插件代码必须返回一个函数，例如：(params, context) => ({ ok: true })')
          }
          return await fn(params, contextData)
        }
        """,
        {"code": code, "params": payload, "contextData": context.to_template_context()},
    )
    return {"result": result, "success": True}


async def _execute_python_plugin(meta: Dict[str, Any], params: Dict[str, Any], context):
    code = meta.get("code", "")
    if not code:
        return {"error": "Python 插件缺少执行代码。"}

    payload = {
        **meta.get("defaults", {}),
        **params,
    }

    safe_globals = {
        "__builtins__": {
            "len": len,
            "min": min,
            "max": max,
            "sum": sum,
            "str": str,
            "int": int,
            "float": float,
            "bool": bool,
            "list": list,
            "dict": dict,
            "range": range,
            "enumerate": enumerate,
        }
    }
    local_vars: Dict[str, Any] = {}
    exec(code, safe_globals, local_vars)
    handler = local_vars.get("run") or safe_globals.get("run")
    if not callable(handler):
        return {"error": "Python 插件代码必须定义 run(params, context) 函数。"}

    result = handler(payload, context.to_template_context())
    if inspect.isawaitable(result):
        result = await result
    return {"result": result, "success": True}


def register_plugin(meta: Dict[str, Any], source_name: str) -> None:
    normalized = _normalize_meta(meta)
    node_type = normalized["type"]
    engine = normalized.get("engine", "js")

    if not node_type:
        raise ValueError("插件缺少 type")

    async def plugin_handler(params: Dict[str, Any], context):
        if engine == "js":
            return await _execute_js_plugin(normalized, params, context)
        if engine == "python":
            return await _execute_python_plugin(normalized, params, context)
        return {"error": f"不支持的插件引擎：{engine}"}

    NODE_REGISTRY[node_type] = plugin_handler
    PLUGIN_META_REGISTRY[node_type] = normalized
    PLUGIN_SOURCE_REGISTRY[node_type] = source_name


def clear_plugins() -> None:
    for node_type in list(PLUGIN_META_REGISTRY.keys()):
        NODE_REGISTRY.pop(node_type, None)
    PLUGIN_META_REGISTRY.clear()
    PLUGIN_SOURCE_REGISTRY.clear()


def load_plugins() -> List[Dict[str, Any]]:
    clear_plugins()
    PLUGINS_DIR.mkdir(parents=True, exist_ok=True)

    for file_path in sorted(PLUGINS_DIR.glob("*.py")):
        if file_path.name == "__init__.py":
            continue

        module_name = f"plugins.{PLUGIN_PREFIX}{file_path.stem}"
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            continue

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)

        meta = getattr(module, "PLUGIN_META", None)
        if isinstance(meta, dict):
            register_plugin(meta, file_path.name)

    return get_plugin_nodes()


def get_plugin_nodes() -> List[Dict[str, Any]]:
    return list(PLUGIN_META_REGISTRY.values())


def sanitize_plugin_type(value: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9_]", "_", value.strip())
    if not re.match(r"^[a-zA-Z]", normalized):
        normalized = f"custom_{normalized}"
    return normalized.lower()


def plugin_file_path(node_type: str) -> Path:
    return PLUGINS_DIR / f"{node_type}.py"


def write_plugin_file(meta: Dict[str, Any]) -> Dict[str, Any]:
    normalized = _normalize_meta(meta)
    node_type = sanitize_plugin_type(normalized["type"])
    normalized["type"] = node_type

    file_path = plugin_file_path(node_type)
    payload = {
        "type": normalized["type"],
        "label": normalized["label"],
        "icon": normalized["icon"],
        "color": normalized["color"],
        "category": normalized["category"],
        "description": normalized["description"],
        "engine": normalized["engine"],
        "code": normalized.get("code", ""),
        "fields": normalized.get("fields", []),
        "defaults": normalized["defaults"],
    }

    file_content = "PLUGIN_META = " + json.dumps(payload, ensure_ascii=False, indent=4) + "\n"
    file_path.write_text(file_content, encoding="utf-8")
    load_plugins()
    return _normalize_meta(payload)


def delete_plugin(node_type: str) -> bool:
    file_path = plugin_file_path(node_type)
    if not file_path.exists():
        return False
    file_path.unlink()
    load_plugins()
    return True
