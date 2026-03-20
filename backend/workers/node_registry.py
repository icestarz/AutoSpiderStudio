from typing import Any, Callable, Dict, List, Optional, Union
from lxml import html as lxml_html
import httpx
import asyncio
import re
import json
import base64
import time
import uuid
import sqlite3
import csv
from pathlib import Path
from sqlalchemy import create_engine, text
from playwright.async_api import async_playwright, Page, Browser
from openpyxl import Workbook


def format_error_message(error: Exception) -> str:
    message = str(error)

    if "Executable doesn't exist" in message or "Please run the following command to download new browsers" in message:
        return "未检测到 Playwright 浏览器内核，请先执行 `python -m playwright install chromium` 安装浏览器。"

    if "No page context available" in message:
        return "当前没有可用的浏览器页面上下文，请先执行页面采集节点。"

    if "Timeout" in message or "timeout" in message:
        return f"执行超时：{message}"

    return message


def build_node_log(message: str, level: str = "info") -> Dict[str, Any]:
    return {
        "level": level,
        "message": message,
        "time": int(time.time() * 1000),
    }

class Context:
    def __init__(self):
        self.run_id = f"run_{uuid.uuid4().hex}"
        self.status = "pending"
        self.nodes: Dict[str, Any] = {}
        self.order: List[str] = []
        self.current: Dict[str, Any] = {"node_id": None}
        self.inputs: Dict[str, Any] = {"prev": None, "parents": []}
        self.globals: Dict[str, Any] = {}
        self.page: Any = None
        self.browser: Any = None
        self._playwright: Any = None
        self._storage: Dict[str, Any] = {}
    
    def get(self, key: str, default: Any = None) -> Any:
        return self.globals.get(key, default)
    
    def set(self, key: str, value: Any):
        self.globals[key] = value

    def set_status(self, status: str):
        self.status = status

    def set_current_node(self, node_id: Optional[str]):
        self.current["node_id"] = node_id

    def set_inputs(self, prev: Optional[Dict[str, Any]], parents: List[Dict[str, Any]]):
        self.inputs = {
            "prev": prev,
            "parents": parents,
        }

    def set_node_state(self, node_id: str, status: str, result: Optional[Dict[str, Any]] = None):
        self.nodes[node_id] = {
            "status": status,
            "result": result,
        }
        if node_id not in self.order:
            self.order.append(node_id)

    def to_template_context(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "status": self.status,
            "nodes": self.nodes,
            "order": self.order,
            "current": self.current,
            "inputs": self.inputs,
            "globals": self.globals,
        }

    def to_run_context(self) -> Dict[str, Any]:
        return self.to_template_context()
    
    def store(self, key: str, value: Any):
        self._storage[key] = value
    
    def get_storage(self, key: str, default: Any = None) -> Any:
        return self._storage.get(key, default)
    
    async def close(self):
        if self.page:
            await self.page.close()
        if self.browser:
            await self.browser.close()
        if self._playwright:
            await self._playwright.stop()


def resolve_params(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    template_context = context.to_template_context()

    def get_path_value(path: str) -> Any:
        parts = path.split('.')
        value: Any = template_context
        for part in parts:
            if isinstance(value, dict):
                value = value.get(part)
            elif isinstance(value, list) and part.isdigit():
                index = int(part)
                value = value[index] if 0 <= index < len(value) else None
            else:
                return None
        return value

    def replace_var(value: str) -> str:
        if not isinstance(value, str):
            return value
        pattern = r'\{\{\s*([\w\.]+)\s*\}\}'
        matches = re.findall(pattern, value)
        result = value
        for match in matches:
            val = get_path_value(match)
            if val is not None:
                result = result.replace('{{ ' + match + ' }}', str(val))
                result = result.replace('{{' + match + '}}', str(val))
        return result
    
    def resolve_value(value: Any) -> Any:
        if isinstance(value, str):
            return replace_var(value)
        elif isinstance(value, dict):
            return {k: resolve_value(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [resolve_value(v) for v in value]
        return value
    
    return {k: resolve_value(v) for k, v in params.items()}


def eval_context(context: Context) -> Dict[str, Any]:
    template_context = context.to_template_context()
    return {
        "nodes": template_context["nodes"],
        "globals": template_context["globals"],
        "current": template_context["current"],
        "inputs": template_context["inputs"],
        "order": template_context["order"],
        "status": template_context["status"],
    }


NODE_REGISTRY: Dict[str, Callable] = {}


def node(name: str):
    def decorator(func: Callable):
        NODE_REGISTRY[name] = func
        return func
    return decorator


@node("http_request")
async def http_request_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    url = params.get("url", "")
    method = params.get("method", "GET").upper()
    headers = params.get("headers", {})
    body = params.get("body")
    timeout = params.get("timeout", 30)
    
    async with httpx.AsyncClient(timeout=timeout) as client:
        if method == "GET":
            response = await client.get(url, headers=headers)
        else:
            response = await client.request(method, url, headers=headers, json=body)
        
        result = {
            "status": response.status_code,
            "headers": dict(response.headers),
            "body": response.text,
            "content_type": response.headers.get("content-type", ""),
            "ok": response.is_success
        }
        
        try:
            result["json"] = response.json()
        except:
            pass
        
        return result


@node("page_crawl")
async def page_crawl_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    url = params.get("url", "")
    wait_selector = params.get("waitSelector")
    wait_time = params.get("waitTime", 0)
    screenshot = params.get("screenshot", False)
    wait_for_load = params.get("waitForLoad", "networkidle")
    show_browser = params.get("showBrowser", False)
    slow_mo = params.get("slowMo", 0)
    
    if not context._playwright:
        context._playwright = await async_playwright().start()
    
    if not context.browser:
        context.browser = await context._playwright.chromium.launch(
            headless=not show_browser,
            slow_mo=slow_mo
        )
    
    context.page = await context.browser.new_page()
    await context.page.goto(url, wait_until=wait_for_load)
    
    if wait_selector:
        try:
            await context.page.wait_for_selector(wait_selector, timeout=10000)
        except:
            pass
    elif wait_time > 0:
        await asyncio.sleep(wait_time)
    
    result = {
        "url": url,
        "html": await context.page.content(),
        "title": await context.page.title(),
        "show_browser": show_browser,
        "slow_mo": slow_mo
    }
    
    if screenshot:
        shot = await context.page.screenshot()
        result["screenshot"] = "data:image/png;base64," + base64.b64encode(shot).decode("utf-8")
    
    return result


@node("browser_screenshot")
async def browser_screenshot_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    if not context.page:
        return {"error": "当前没有可用的浏览器页面上下文，请先执行页面采集节点。"}

    full_page = params.get("fullPage", True)
    selector = params.get("selector", "")

    try:
        if selector:
            locator = context.page.locator(selector).first
            try:
                await locator.wait_for(state="visible", timeout=3000)
                shot = await locator.screenshot()
            except Exception:
                shot = await context.page.screenshot(full_page=full_page)
        else:
            shot = await context.page.screenshot(full_page=full_page)

        return {
            "captured": True,
            "selector": selector or None,
            "fullPage": full_page,
            "screenshot": "data:image/png;base64," + base64.b64encode(shot).decode("utf-8")
        }
    except Exception as e:
        return {"error": format_error_message(e), "captured": False}


@node("data_extract")
async def data_extract_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    html = context.get("last_html") or context.get("html", "")
    if context.page:
        try:
            html = await context.page.content()
            context.set("last_html", html)
        except Exception:
            pass
    selectors = params.get("selectors", [])
    
    if not html:
        return {"error": "当前没有可提取的 HTML 内容，请先执行页面采集或 HTTP 请求节点。", "data": []}
    
    tree = lxml_html.fromstring(html)
    results = []
    extracted: Dict[str, List[Any]] = {}
    
    for selector in selectors:
        selector_type = selector.get("type", "css")
        expr = selector.get("expr", "")
        name = selector.get("name", "")
        attr = selector.get("attr", "")
        
        if selector_type == "css":
            try:
                elements = tree.cssselect(expr)
            except:
                elements = []
        else:
            elements = tree.xpath(expr)
        
        values = []
        for elem in elements:
            if attr and hasattr(elem, 'get'):
                values.append(elem.get(attr))
            elif hasattr(elem, 'text_content'):
                values.append(elem.text_content().strip())
            elif hasattr(elem, 'text') and elem.text is not None:
                values.append(str(elem.text).strip())
            elif isinstance(elem, str):
                values.append(elem.strip())
            else:
                values.append(str(elem))
        
        results.append({"name": name, "values": values, "count": len(values)})
        if name:
            extracted[name] = values

    rows: List[Dict[str, Any]] = []
    if extracted:
        row_count = max((len(values) for values in extracted.values()), default=0)
        for index in range(row_count):
            row: Dict[str, Any] = {}
            for key, values in extracted.items():
                row[key] = values[index] if index < len(values) else None
            rows.append(row)

    return {"data": rows, "fields": results, "extracted": extracted}


@node("json_parse")
def json_parse_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    source = params.get("source", "body")
    json_str = context.get(source) or params.get("jsonString", "")
    
    try:
        data = json.loads(json_str) if isinstance(json_str, str) else json_str
        return {"data": data, "parsed": True}
    except json.JSONDecodeError as e:
        return {"error": f"JSON 解析失败：{e}", "parsed": False}


@node("js_execute")
async def js_execute_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    code = params.get("code", "")
    
    if not context.page:
        return {"error": "当前没有可用的浏览器页面上下文，请先执行页面采集节点。"}
    
    try:
        result = await context.page.evaluate(code)
        return {"result": result, "success": True}
    except Exception as e:
        return {"error": format_error_message(e), "success": False}


@node("if_condition")
def if_condition_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    condition = params.get("condition", "")
    
    try:
        result = eval(condition, eval_context(context))
        return {"continue": bool(result), "condition_met": result}
    except Exception as e:
        return {"continue": False, "error": str(e), "condition_met": False}


@node("for_each")
def for_each_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    items_expr = params.get("items", "")
    var_name = params.get("varName", "item")
    
    items = context.get(items_expr)
    if items is None:
        try:
            items = eval(items_expr, eval_context(context))
        except:
            items = []
    
    if not isinstance(items, list):
        items = [items] if items else []
    
    return {"items": items, "count": len(items), "varName": var_name}


@node("while")
def while_condition_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    condition = params.get("condition", "")
    max_iterations = params.get("maxIterations", 100)
    
    current_iteration = context.get("_while_iteration", 0)
    
    if current_iteration >= max_iterations:
        return {"stopped": True, "reason": "max_iterations", "iteration": current_iteration}
    
    try:
        result = eval(condition, eval_context(context))
        context.set("_while_iteration", current_iteration + 1)
        return {"continue": bool(result), "iteration": current_iteration}
    except Exception as e:
        return {"continue": False, "error": str(e)}


@node("data_store")
def data_store_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    collection = params.get("collection", "default")
    data_key = params.get("dataKey", "")
    storage_type = params.get("storageType", "text")
    output_dir = Path(params.get("outputDir", "./data/exports"))
    file_name = params.get("fileName", f"{collection}_{context.run_id}")
    text_format = params.get("textFormat", "json")
    db_type = params.get("dbType", "sqlite")
    database_path = Path(params.get("databaseAddress") or params.get("databasePath", "./data/autospider_outputs.db"))
    database_host = params.get("host", "127.0.0.1")
    database_port = params.get("port")
    database_name = params.get("databaseName", collection)
    username = params.get("username", "")
    password = params.get("password", "")
    table_name = params.get("tableName", collection)
    column_mappings = params.get("columnMappings", [])
    table_mode = "columns" if column_mappings else params.get("tableMode", "payload")
    
    if data_key:
        data = context.get(data_key)
    else:
        data = context.get("extracted") or context.get("data", [])
        if not data:
            prev_input = context.inputs.get("prev") if isinstance(context.inputs, dict) else None
            if isinstance(prev_input, dict):
                prev_result = prev_input.get("result") or {}
                data = prev_result.get("data") or prev_result.get("raw") or []

    if not isinstance(data, list):
        if isinstance(data, dict):
            data = [data]
        else:
            data = [data] if data is not None else []

    output_dir.mkdir(parents=True, exist_ok=True)
    context.store(f"collection_{collection}", data)

    if storage_type == "excel":
        file_path = output_dir / f"{file_name}.xlsx"
        if file_path.exists():
            from openpyxl import load_workbook
            workbook = load_workbook(file_path)
            sheet: Any = workbook.active
        else:
            workbook = Workbook()
            sheet = workbook.active
            if sheet is None:
                sheet = workbook.create_sheet("Sheet1")
            sheet.title = collection[:31] or "Sheet1"
        rows = _normalize_rows_for_table(data)
        mapped_rows, headers = _apply_column_mappings(rows, column_mappings)
        if mapped_rows:
            if sheet.max_row == 1 and sheet.cell(1, 1).value is None:
                sheet.append(headers)
            elif sheet.max_row == 1 and [sheet.cell(1, i + 1).value for i in range(len(headers))] != headers:
                sheet.delete_rows(1, sheet.max_row)
                sheet.append(headers)
            for row in mapped_rows:
                sheet.append([_serialize_cell_value(row.get(header)) for header in headers])
        else:
            if sheet.max_row == 1 and sheet.cell(1, 1).value is None:
                sheet.append(["value"])
        workbook.save(file_path)
        return {
            "stored": True,
            "collection": collection,
            "count": len(data),
            "storageType": storage_type,
            "filePath": str(file_path),
            "data": data,
        }

    if storage_type == "database":
        inserted, connection_info = _write_rows_to_database(
            db_type=db_type,
            database_path=database_path,
            host=database_host,
            port=database_port,
            database_name=database_name,
            username=username,
            password=password,
            table_name=table_name,
            collection=collection,
            run_id=context.run_id,
            data=data,
            table_mode=table_mode,
            column_mappings=column_mappings,
        )
        return {
            "stored": True,
            "collection": collection,
            "count": inserted,
            "storageType": storage_type,
            "dbType": db_type,
            "databaseAddress": connection_info,
            "tableName": table_name,
            "tableMode": table_mode,
            "data": data,
        }

    suffix = "txt" if text_format == "txt" else "csv" if text_format == "csv" else "json"
    file_path = output_dir / f"{file_name}.{suffix}"
    if text_format == "txt":
        lines = _stringify_text_lines(data)
        file_exists = file_path.exists()
        with file_path.open("a", encoding="utf-8") as txt_file:
            if file_exists and file_path.stat().st_size > 0:
                txt_file.write("\n")
            txt_file.write("\n".join(lines))
    elif text_format == "csv":
        rows = _normalize_rows_for_table(data)
        _write_rows_to_csv(file_path, rows, append=True)
    else:
        existing: List[Any] = []
        if file_path.exists():
            try:
                loaded = json.loads(file_path.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    existing = loaded
            except Exception:
                existing = []
        existing.extend(data)
        file_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "stored": True,
        "collection": collection,
        "count": len(data),
        "storageType": storage_type,
        "filePath": str(file_path),
        "data": data,
    }


def _get_nested_value(data: Any, path: str) -> Any:
    value = data
    for part in path.split('.'):
        if isinstance(value, dict):
            value = value.get(part)
        elif isinstance(value, list) and part.isdigit():
            index = int(part)
            value = value[index] if 0 <= index < len(value) else None
        else:
            return None
    return value


def _normalize_rows_for_table(data: List[Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for item in data:
        if isinstance(item, dict):
            rows.append(item)
        else:
            rows.append({"value": item})
    return rows


def _apply_column_mappings(rows: List[Dict[str, Any]], mappings: List[Dict[str, Any]]) -> tuple[List[Dict[str, Any]], List[str]]:
    valid_mappings = [
        mapping for mapping in mappings
        if isinstance(mapping, dict) and mapping.get("sourceKey") and mapping.get("columnName")
    ]
    if not valid_mappings:
        headers = list(rows[0].keys()) if rows else ["value"]
        return rows, headers

    mapped_rows: List[Dict[str, Any]] = []
    headers = [str(mapping["columnName"]) for mapping in valid_mappings]
    for row in rows:
        mapped_row: Dict[str, Any] = {}
        for mapping in valid_mappings:
            mapped_row[str(mapping["columnName"])] = _get_nested_value(row, str(mapping["sourceKey"]))
        mapped_rows.append(mapped_row)
    return mapped_rows, headers


def _serialize_cell_value(value: Any) -> Any:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def _stringify_text_lines(data: List[Any]) -> List[str]:
    lines: List[str] = []
    for item in data:
        if isinstance(item, str):
            lines.append(item)
        else:
            lines.append(json.dumps(item, ensure_ascii=False))
    return lines


def _write_rows_to_csv(file_path: Path, rows: List[Dict[str, Any]], append: bool = False) -> None:
    headers = sorted({key for row in rows for key in row.keys()}) if rows else ["value"]
    file_exists = file_path.exists()
    mode = "a" if append else "w"
    with file_path.open(mode, newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=headers)
        if not append or not file_exists or file_path.stat().st_size == 0:
            writer.writeheader()
        for row in rows:
            writer.writerow({key: _serialize_cell_value(row.get(key)) for key in headers})


def _safe_table_name(name: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9_]", "_", name or "default")
    if not re.match(r"^[a-zA-Z_]", normalized):
        normalized = f"t_{normalized}"
    return normalized


def _get_database_url(db_type: str, database_path: Path, host: str, port: Any, database_name: str, username: str, password: str) -> tuple[str, str]:
    if db_type == "sqlite":
        database_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{database_path.as_posix()}", str(database_path)

    if db_type == "mysql":
        final_port = port or 3306
        display = f"mysql://{host}:{final_port}/{database_name}"
        return f"mysql+pymysql://{username}:{password}@{host}:{final_port}/{database_name}", display

    final_port = port or 5432
    display = f"postgresql://{host}:{final_port}/{database_name}"
    return f"postgresql+psycopg2://{username}:{password}@{host}:{final_port}/{database_name}", display


def _write_rows_to_database(
    db_type: str,
    database_path: Path,
    host: str,
    port: Any,
    database_name: str,
    username: str,
    password: str,
    table_name: str,
    collection: str,
    run_id: str,
    data: List[Any],
    table_mode: str,
    column_mappings: List[Dict[str, Any]],
) -> tuple[int, str]:
    database_url, display_address = _get_database_url(db_type, database_path, host, port, database_name, username, password)
    safe_table = _safe_table_name(table_name)
    engine = create_engine(database_url)
    rows = _normalize_rows_for_table(data)

    with engine.begin() as connection:
        if table_mode == "columns":
            mapped_rows, mapped_headers = _apply_column_mappings(rows, column_mappings)
            dynamic_columns = mapped_headers or ["value"]
            column_sql = ",\n                ".join([f'"{_safe_table_name(col)}" TEXT' for col in dynamic_columns])
            connection.execute(text(
                f'''
                CREATE TABLE IF NOT EXISTS {safe_table} (
                    {_id_column_sql(db_type)}
                    run_id TEXT,
                    collection TEXT,
                    {column_sql},
                    {_created_at_column_sql(db_type)}
                )
                '''
            ))

            if db_type == "sqlite":
                pragma_rows = connection.execute(text(f"PRAGMA table_info({safe_table})")).fetchall()
                existing_columns = {row[1] for row in pragma_rows}
                for column in dynamic_columns:
                    safe_column = _safe_table_name(column)
                    if safe_column not in existing_columns:
                        connection.execute(text(f'ALTER TABLE {safe_table} ADD COLUMN "{safe_column}" TEXT'))

            rows_to_insert = []
            insert_columns = ["run_id", "collection", *[_safe_table_name(col) for col in dynamic_columns]]
            for row in mapped_rows:
                rows_to_insert.append({
                    "run_id": run_id,
                    "collection": collection,
                    **{_safe_table_name(col): _serialize_cell_value(row.get(col)) for col in dynamic_columns},
                })
            if rows_to_insert:
                column_clause = ", ".join([f'"{column}"' for column in insert_columns])
                value_clause = ", ".join([f':{column}' for column in insert_columns])
                connection.execute(text(f"INSERT INTO {safe_table} ({column_clause}) VALUES ({value_clause})"), rows_to_insert)
            return len(rows_to_insert), display_address

        connection.execute(text(
            f'''
            CREATE TABLE IF NOT EXISTS {safe_table} (
                {_id_column_sql(db_type)}
                run_id TEXT,
                collection TEXT,
                payload TEXT,
                {_created_at_column_sql(db_type)}
            )
            '''
        ))
        rows_to_insert = [{"run_id": run_id, "collection": collection, "payload": json.dumps(item, ensure_ascii=False)} for item in data]
        if rows_to_insert:
            connection.execute(text(f"INSERT INTO {safe_table} (run_id, collection, payload) VALUES (:run_id, :collection, :payload)"), rows_to_insert)
        return len(rows_to_insert), display_address


def _id_column_sql(db_type: str) -> str:
    if db_type == "postgresql":
        return "id BIGSERIAL PRIMARY KEY,"
    if db_type == "mysql":
        return "id BIGINT PRIMARY KEY AUTO_INCREMENT,"
    return "id INTEGER PRIMARY KEY AUTOINCREMENT,"


def _created_at_column_sql(db_type: str) -> str:
    if db_type == "postgresql":
        return "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
    if db_type == "mysql":
        return "created_at DATETIME DEFAULT CURRENT_TIMESTAMP"
    return "created_at DATETIME DEFAULT CURRENT_TIMESTAMP"


def test_database_connection(
    db_type: str,
    database_address: str,
    host: str,
    port: Any,
    database_name: str,
    username: str,
    password: str,
) -> Dict[str, Any]:
    database_url, display_address = _get_database_url(
        db_type=db_type,
        database_path=Path(database_address or "./data/autospider_outputs.db"),
        host=host,
        port=port,
        database_name=database_name,
        username=username,
        password=password,
    )
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"success": True, "message": "数据库连接成功", "databaseAddress": display_address}
    except Exception as error:
        return {"success": False, "message": format_error_message(error), "databaseAddress": display_address}


@node("log")
def log_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    message = params.get("message", "")
    level = params.get("level", "info")
    
    resolved = resolve_params({"message": message}, context)
    
    return {
        "message": resolved["message"],
        "level": level,
        "logged": True
    }


@node("set_variable")
def set_variable_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    var_name = params.get("name", "")
    value = params.get("value")
    
    resolved_value = resolve_params({"value": value}, context)["value"]
    context.set(var_name, resolved_value)
    
    return {"set": True, "name": var_name, "value": resolved_value}


@node("browser_click")
async def browser_click_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    selector = params.get("selector", "")
    timeout = params.get("timeout", 5000)
    button = params.get("button", "left")
    
    if not context.page:
        return {"error": "当前没有可用的浏览器页面上下文，请先执行页面采集节点。"}
    
    try:
        await context.page.click(selector, timeout=timeout, button=button)
        return {"clicked": True, "selector": selector}
    except Exception as e:
        return {"error": format_error_message(e), "clicked": False}


@node("browser_input")
async def browser_input_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    selector = params.get("selector", "")
    value = params.get("value", "")
    press_enter = params.get("pressEnter", False)
    clear_first = params.get("clearFirst", True)
    
    if not context.page:
        return {"error": "当前没有可用的浏览器页面上下文，请先执行页面采集节点。"}
    
    try:
        if clear_first:
            await context.page.fill(selector, "")
        await context.page.fill(selector, value)
        if press_enter:
            await context.page.press(selector, "Enter")
        return {"filled": True, "selector": selector, "value": value}
    except Exception as e:
        return {"error": format_error_message(e), "filled": False}


@node("browser_wait")
async def browser_wait_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    wait_type = params.get("type", "selector")
    value = params.get("value", "")
    timeout = params.get("timeout", 5000)
    
    if not context.page:
        return {"error": "当前没有可用的浏览器页面上下文，请先执行页面采集节点。"}
    
    try:
        if wait_type == "selector":
            await context.page.wait_for_selector(value, timeout=timeout)
        elif wait_type == "navigation":
            await context.page.wait_for_load_state("networkidle")
        elif wait_type == "timeout":
            await asyncio.sleep(int(value) / 1000)
        elif wait_type == "function":
            await context.page.wait_for_function(value, timeout=timeout)
        return {"waited": True, "type": wait_type}
    except Exception as e:
        return {"error": format_error_message(e), "waited": False}


@node("browser_scroll")
async def browser_scroll_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    direction = params.get("direction", "down")
    amount = params.get("amount", 300)
    selector = params.get("selector", "")
    
    if not context.page:
        return {"error": "当前没有可用的浏览器页面上下文，请先执行页面采集节点。"}
    
    try:
        if selector:
            await context.page.locator(selector).scroll_into_view_if_needed()
        else:
            if direction == "down":
                await context.page.evaluate(f"window.scrollBy(0, {amount})")
            else:
                await context.page.evaluate(f"window.scrollBy(0, {-amount})")
        return {"scrolled": True, "direction": direction}
    except Exception as e:
        return {"error": format_error_message(e), "scrolled": False}


@node("wait")
async def wait_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    seconds = params.get("seconds", 1)
    await asyncio.sleep(seconds)
    return {"waited": seconds}


@node("filter")
def filter_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    source_key = params.get("source", "")
    condition = params.get("condition", "")
    
    items = context.get(source_key, [])
    if not isinstance(items, list):
        items = [items]
    
    if not condition:
        return {"filtered": items, "count": len(items)}
    
    filtered = []
    for i, item in enumerate(items):
        try:
            if eval(condition, {"item": item, "index": i, **eval_context(context)}):
                filtered.append(item)
        except:
            pass
    
    return {"filtered": filtered, "count": len(filtered), "original_count": len(items)}


@node("merge")
def merge_handler(params: Dict[str, Any], context: Context) -> Dict[str, Any]:
    sources = params.get("sources", [])
    
    merged = []
    for source in sources:
        data = context.get(source, [])
        if isinstance(data, list):
            merged.extend(data)
        else:
            merged.append(data)
    
    return {"merged": merged, "count": len(merged)}


def get_node_types() -> List[Dict[str, str]]:
    return [
        {"type": name, "label": name.replace("_", " ").title()}
        for name in NODE_REGISTRY.keys()
    ]
