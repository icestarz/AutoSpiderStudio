from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import time
import asyncio
import base64
import inspect
from urllib.parse import urljoin

from schemas.task import ExecutionLog, NodeError, NodeLogEntry, NodeMetrics, NodeResult
from workers.node_registry import Context, NODE_REGISTRY, format_error_message, resolve_params


NODE_LABELS = {
    "http_request": "HTTP 请求",
    "page_crawl": "页面采集",
    "browser_screenshot": "截取浏览器画面",
    "data_extract": "数据提取",
    "json_parse": "JSON 解析",
    "js_execute": "JS 执行",
    "if_condition": "条件判断",
    "for_each": "循环",
    "pagination_loop": "分页循环",
    "detail_loop": "详情循环",
    "data_store": "数据存储",
    "log": "日志",
    "browser_click": "浏览器点击",
    "browser_input": "浏览器输入",
    "browser_wait": "浏览器等待",
    "browser_scroll": "浏览器滚动",
    "wait": "等待",
}


def now_ms() -> int:
    return int(time.time() * 1000)


async def call_node_handler(handler: Any, params: Dict[str, Any], context: Context) -> Any:
    result = handler(params, context)
    if inspect.isawaitable(result):
        return await result
    return result


def evaluate_condition(expression: str, context: Context) -> bool:
    if not expression:
        return False
    template_context = context.to_template_context()
    try:
        return bool(eval(expression, {"nodes": template_context["nodes"], "globals": template_context["globals"], "inputs": template_context["inputs"]}))
    except Exception:
        return False


def get_node_label(node_type: str, params: Dict[str, Any]) -> str:
    custom_label = params.get("label")
    if isinstance(custom_label, str) and custom_label:
        return custom_label
    return NODE_LABELS.get(node_type, node_type)


def build_success_message(node_type: str, node_result: NodeResult) -> str:
    label = NODE_LABELS.get(node_type, node_type)
    data = node_result.data
    raw = node_result.raw if isinstance(node_result.raw, dict) else {}

    if node_type == "http_request":
        return f"{label}执行成功，状态码：{raw.get('status', '-')}"
    if node_type == "page_crawl":
        return f"{label}执行成功，页面标题：{data.get('title', '-') if isinstance(data, dict) else '-'}"
    if node_type == "browser_screenshot":
        return f"{label}执行成功，已生成截图"
    if node_type == "data_extract":
        count = len(data) if isinstance(data, list) else 0
        return f"{label}执行成功，提取字段数：{count}"
    if node_type == "data_store":
        collection = data.get("collection", "default") if isinstance(data, dict) else "default"
        return f"{label}执行成功，目标集合：{collection}"
    if node_type == "pagination_loop":
        pages = data.get("pages", 0) if isinstance(data, dict) else 0
        return f"{label}执行成功，共完成 {pages} 页采集"
    if node_type == "detail_loop":
        count = data.get("processed_count", 0) if isinstance(data, dict) else 0
        return f"{label}执行成功，共处理 {count} 条详情"
    return f"{label}执行成功"


def normalize_data(node_type: str, raw_result: Dict[str, Any]) -> Any:
    if node_type == "http_request":
        return {
            "status": raw_result.get("status"),
            "ok": raw_result.get("ok"),
            "content_type": raw_result.get("content_type"),
            "json": raw_result.get("json"),
            "text": raw_result.get("body"),
        }
    if node_type == "page_crawl":
        return {
            "url": raw_result.get("url"),
            "title": raw_result.get("title"),
            "show_browser": raw_result.get("show_browser"),
        }
    if node_type == "browser_screenshot":
        return {
            "captured": raw_result.get("captured"),
            "selector": raw_result.get("selector"),
            "fullPage": raw_result.get("fullPage"),
        }
    if node_type == "data_extract":
        return raw_result.get("data") or raw_result.get("extracted")
    if node_type == "json_parse":
        return raw_result.get("data")
    if node_type == "js_execute":
        return raw_result.get("result")
    if node_type == "if_condition":
        return {
            "continue": raw_result.get("continue"),
            "condition_met": raw_result.get("condition_met"),
        }
    if node_type == "for_each":
        return {
            "items": raw_result.get("items", []),
            "count": raw_result.get("count", 0),
            "varName": raw_result.get("varName", "item"),
        }
    if node_type == "data_store":
        return {
            "stored": raw_result.get("stored"),
            "collection": raw_result.get("collection"),
            "count": raw_result.get("count"),
        }
    if node_type == "pagination_loop":
        return {
            "pages": raw_result.get("pages", 0),
            "items_count": raw_result.get("items_count", 0),
            "stopped_reason": raw_result.get("stopped_reason"),
        }
    if node_type == "detail_loop":
        return {
            "items_count": raw_result.get("items_count", 0),
            "processed_count": raw_result.get("processed_count", 0),
            "stopped_reason": raw_result.get("stopped_reason"),
        }
    if node_type == "log":
        return {
            "message": raw_result.get("message"),
            "level": raw_result.get("level"),
        }
    return raw_result.get("result", raw_result)


def build_node_result(node_type: str, raw_result: Dict[str, Any], start_ms: int, end_ms: int) -> NodeResult:
    error_message = raw_result.get("error") if isinstance(raw_result, dict) else None
    success = not bool(error_message)
    logs = raw_result.get("logs", []) if isinstance(raw_result, dict) else []
    node_logs = [
        NodeLogEntry(level=item.get("level", "info"), message=item.get("message", ""), time=item.get("time", end_ms))
        for item in logs
        if isinstance(item, dict)
    ]

    return NodeResult(
        success=success,
        data=normalize_data(node_type, raw_result if isinstance(raw_result, dict) else {}),
        error=NodeError(message=str(error_message) if error_message else None),
        logs=node_logs,
        raw=raw_result,
        metrics=NodeMetrics(duration_ms=end_ms - start_ms, start_time=start_ms, end_time=end_ms),
    )


def count_result_items(node_result: Optional[NodeResult]) -> int:
    if node_result is None:
        return 0
    data = node_result.data
    if isinstance(data, list):
        return len(data)
    if isinstance(data, dict):
        if all(isinstance(value, list) for value in data.values()):
            return max((len(value) for value in data.values()), default=0)
        if isinstance(data.get("count"), int):
            return int(data.get("count", 0))
        return 1 if data else 0
    return 1 if data is not None else 0


class SpiderRunner:
    def __init__(self, flow_data: Dict[str, Any]):
        self.nodes = {n["id"]: n for n in flow_data.get("nodes", [])}
        self.edges = flow_data.get("edges", [])
        self.context = Context()
        self.logs: List[ExecutionLog] = []
        self.results: List[Dict[str, Any]] = []

    def _get_outgoing_edges(self, node_id: str, handle: Optional[str] = None) -> List[Dict[str, Any]]:
        return [
            e for e in self.edges
            if e.get("source") == node_id and (handle is None or e.get("sourceHandle") == handle)
        ]

    def _build_adjacency(self) -> Dict[str, List[str]]:
        adj = {node_id: [] for node_id in self.nodes}
        for edge in self.edges:
            source = edge.get("source")
            target = edge.get("target")
            if source in adj and target in adj:
                adj[source].append(target)
        return adj

    def _topological_sort(self) -> List[str]:
        adj = self._build_adjacency()
        in_degree = {node_id: 0 for node_id in self.nodes}
        for neighbors in adj.values():
            for target in neighbors:
                in_degree[target] += 1

        queue = [node_id for node_id, degree in in_degree.items() if degree == 0]
        result: List[str] = []
        while queue:
            node_id = queue.pop(0)
            result.append(node_id)
            for neighbor in adj[node_id]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        return result if len(result) == len(self.nodes) else list(self.nodes.keys())

    def _get_parent_states(self, node_id: str) -> List[Dict[str, Any]]:
        parents: List[Dict[str, Any]] = []
        for edge in self.edges:
            if edge.get("target") != node_id:
                continue
            source_id = edge.get("source")
            if not source_id:
                continue
            source_node = self.nodes.get(source_id, {})
            source_state = self.context.nodes.get(source_id)
            parents.append(
                {
                    "node_id": source_id,
                    "node_type": source_node.get("type"),
                    "label": (source_node.get("data") or {}).get("label") or source_node.get("type"),
                    "status": source_state.get("status") if isinstance(source_state, dict) else None,
                    "result": source_state.get("result") if isinstance(source_state, dict) else None,
                }
            )
        return parents

    async def _run_node_by_id(self, node_id: str) -> Tuple[bool, NodeResult]:
        node = self.nodes.get(node_id)
        if not node:
            result = NodeResult(success=False, data=None, error=NodeError(message=f"节点不存在：{node_id}"), logs=[], raw={}, metrics=NodeMetrics())
            return False, result
        return await self._execute_node(node)

    async def _wait_after_pagination(self, wait_type: str, wait_value: Any, timeout: int) -> None:
        if not self.context.page:
            return
        if wait_type == "selector" and wait_value:
            await self.context.page.wait_for_selector(str(wait_value), timeout=timeout)
        elif wait_type == "navigation":
            await self.context.page.wait_for_load_state("networkidle", timeout=timeout)
        elif wait_type == "timeout" and wait_value:
            await asyncio.sleep(float(wait_value) / 1000)

    async def _capture_pagination_page(self, selector: str) -> Optional[str]:
        if not self.context.page:
            return None
        try:
            if selector:
                locator = self.context.page.locator(selector).first
                await locator.wait_for(state="visible", timeout=3000)
                shot = await locator.screenshot()
            else:
                shot = await self.context.page.screenshot(full_page=False)
            return "data:image/png;base64," + base64.b64encode(shot).decode("utf-8")
        except Exception:
            try:
                shot = await self.context.page.screenshot(full_page=False)
                return "data:image/png;base64," + base64.b64encode(shot).decode("utf-8")
            except Exception:
                return None

    async def _ensure_next_clickable(self, next_selector: str, ensure_visible: bool, ensure_enabled: bool, timeout: int) -> bool:
        if not self.context.page or not next_selector:
            return False
        try:
            locator = self.context.page.locator(next_selector).first
            if ensure_visible:
                await locator.wait_for(state="visible", timeout=timeout)
            if ensure_enabled:
                return await locator.is_enabled()
            return True
        except Exception:
            return False

    async def _execute_pagination_loop(self, node_id: str, params: Dict[str, Any]) -> NodeResult:
        if not self.context.page:
            return NodeResult(success=False, data=None, error=NodeError(message="分页循环需要浏览器页面上下文，请先执行页面采集节点。"), logs=[], raw={}, metrics=NodeMetrics())

        start_ms = now_ms()
        current_page = int(params.get("startPage", 1))
        max_pages = int(params.get("maxPages", 10))
        extract_node_id = str(params.get("extractNodeId", "")).strip()
        store_node_id = str(params.get("storeNodeId", "")).strip()
        subflow_node_ids = params.get("subflowNodeIds", []) or []
        next_selector = str(params.get("nextSelector", "")).strip()
        disabled_selector = str(params.get("disabledNextSelector", "")).strip()
        stop_when_missing = bool(params.get("stopWhenMissing", True))
        stop_when_disabled = bool(params.get("stopWhenDisabled", True))
        wait_type = str(params.get("waitType", "selector"))
        wait_value = params.get("waitValue", "")
        wait_timeout = int(params.get("waitTimeout", 8000))
        stop_condition = str(params.get("stopCondition", "")).strip()
        capture_each_page = bool(params.get("captureEachPage", False))
        capture_timing = str(params.get("captureTiming", "after_extract"))
        capture_selector = str(params.get("captureSelector", "")).strip()
        ensure_next_visible = bool(params.get("ensureNextVisible", True))
        ensure_next_enabled = bool(params.get("ensureNextEnabled", False))
        page_results: List[Dict[str, Any]] = []
        total_items = 0
        stopped_reason = "max_pages"

        while current_page <= max_pages:
            self.context.set("current_page", current_page)
            self.context.globals["pagination"] = {
                "current_page": current_page,
                "max_pages": max_pages,
                "loop_count": len(page_results) + 1,
            }
            page_result: Dict[str, Any] = {"page": current_page, "count": 0}
            if capture_each_page and capture_timing == "before_extract":
                screenshot = await self._capture_pagination_page(capture_selector)
                if screenshot:
                    page_result["screenshot"] = screenshot
            extract_result: Optional[NodeResult] = None
            ordered_subflow = [str(node_id) for node_id in subflow_node_ids if node_id]
            if not ordered_subflow:
                if extract_node_id:
                    ordered_subflow.append(extract_node_id)
                if store_node_id:
                    ordered_subflow.append(store_node_id)

            for sub_node_id in ordered_subflow:
                _, sub_result = await self._run_node_by_id(sub_node_id)
                if sub_node_id == extract_node_id or (extract_result is None and self.nodes.get(sub_node_id, {}).get("type") == "data_extract"):
                    extract_result = sub_result

            item_count = count_result_items(extract_result)
            total_items += item_count
            page_result["count"] = item_count
            if capture_each_page and capture_timing == "after_extract":
                screenshot = await self._capture_pagination_page(capture_selector)
                if screenshot:
                    page_result["screenshot"] = screenshot
            page_results.append(page_result)

            if stop_condition and evaluate_condition(stop_condition, self.context):
                stopped_reason = "stop_condition"
                break

            has_next = await self.context.page.locator(next_selector).count() > 0 if next_selector else False
            if not has_next and stop_when_missing:
                stopped_reason = "next_not_found"
                break

            if disabled_selector:
                is_disabled = await self.context.page.locator(disabled_selector).count() > 0
                if is_disabled and stop_when_disabled:
                    stopped_reason = "next_disabled"
                    break

            if not next_selector:
                stopped_reason = "next_selector_missing"
                break

            if not await self._ensure_next_clickable(next_selector, ensure_next_visible, ensure_next_enabled, wait_timeout):
                stopped_reason = "next_not_clickable"
                break

            await self.context.page.click(next_selector)
            await self._wait_after_pagination(wait_type, wait_value, wait_timeout)
            current_page += 1

        end_ms = now_ms()
        return NodeResult(
            success=True,
            data={"pages": len(page_results), "items_count": total_items, "stopped_reason": stopped_reason, "stopped_page": page_results[-1]["page"] if page_results else 0},
            error=NodeError(),
            logs=[],
            raw={"page_results": page_results},
            metrics=NodeMetrics(duration_ms=end_ms - start_ms, start_time=start_ms, end_time=end_ms),
        )

    async def _execute_detail_loop(self, node_id: str, params: Dict[str, Any]) -> NodeResult:
        if not self.context.page:
            return NodeResult(success=False, data=None, error=NodeError(message="详情循环需要浏览器页面上下文，请先执行页面采集节点。"), logs=[], raw={}, metrics=NodeMetrics())

        start_ms = now_ms()
        source_node_id = str(params.get("sourceNodeId", "")).strip()
        url_field = str(params.get("urlField", "detail_url")).strip()
        wait_selector = str(params.get("waitSelector", "")).strip()
        wait_timeout = int(params.get("waitTimeout", 8000))
        detail_extract_node_id = str(params.get("detailExtractNodeId", "")).strip()
        detail_store_node_id = str(params.get("detailStoreNodeId", "")).strip()
        back_to_list = bool(params.get("backToList", True))
        items: List[Dict[str, Any]] = []
        processed_results: List[Dict[str, Any]] = []
        stopped_reason = "completed"

        source_state = self.context.nodes.get(source_node_id, {}) if source_node_id else {}
        source_result = source_state.get("result", {}) if isinstance(source_state, dict) else {}
        source_data = source_result.get("data", []) if isinstance(source_result, dict) else []
        if isinstance(source_data, list):
            items = [item for item in source_data if isinstance(item, dict)]

        for index, item in enumerate(items, start=1):
            raw_url = item.get(url_field)
            if not raw_url:
                continue
            target_url = urljoin(self.context.page.url, str(raw_url))
            await self.context.page.goto(target_url, wait_until="networkidle")
            if wait_selector:
                await self.context.page.wait_for_selector(wait_selector, timeout=wait_timeout)

            self.context.globals["current_detail_index"] = index
            self.context.globals["current_detail_url"] = target_url
            self.context.globals["current_detail_item"] = item

            detail_result: Optional[NodeResult] = None
            if detail_extract_node_id:
                _, detail_result = await self._run_node_by_id(detail_extract_node_id)
            if detail_store_node_id:
                await self._run_node_by_id(detail_store_node_id)

            processed_results.append({
                "index": index,
                "url": target_url,
                "success": detail_result.success if detail_result else True,
            })

            if back_to_list:
                await self.context.page.go_back(wait_until="networkidle")
                if wait_selector:
                    await self.context.page.wait_for_selector(wait_selector, timeout=wait_timeout)

        end_ms = now_ms()
        return NodeResult(
            success=True,
            data={"items_count": len(items), "processed_count": len(processed_results), "stopped_reason": stopped_reason},
            error=NodeError(),
            logs=[],
            raw={"detail_results": processed_results},
            metrics=NodeMetrics(duration_ms=end_ms - start_ms, start_time=start_ms, end_time=end_ms),
        )

    async def _execute_node(self, node: Dict[str, Any]) -> Tuple[bool, NodeResult]:
        node_id = node["id"]
        node_type = node.get("type", "")
        params = node.get("data", {}) or node.get("params", {})
        display_label = get_node_label(node_type, params)
        start_ms = now_ms()
        parents = self._get_parent_states(node_id)
        self.context.set_inputs(parents[0] if parents else None, parents)

        self.context.set_current_node(node_id)
        self.context.set_node_state(node_id, "running")
        self.logs.append(ExecutionLog(node_id=node_id, node_type=node_type, status="running", message=f"开始执行{display_label}"))

        handler = NODE_REGISTRY.get(node_type)
        if node_type == "pagination_loop":
            node_result = await self._execute_pagination_loop(node_id, params)
            node_status = "success" if node_result.success else "failed"
            self.context.set_node_state(node_id, node_status, node_result.model_dump())
            self.logs.append(ExecutionLog(node_id=node_id, node_type=node_type, status=node_status, message=build_success_message(node_type, node_result) if node_result.success else node_result.error.message, result=node_result.model_dump()))
            return node_result.success, node_result

        if node_type == "detail_loop":
            node_result = await self._execute_detail_loop(node_id, params)
            node_status = "success" if node_result.success else "failed"
            self.context.set_node_state(node_id, node_status, node_result.model_dump())
            self.logs.append(ExecutionLog(node_id=node_id, node_type=node_type, status=node_status, message=build_success_message(node_type, node_result) if node_result.success else node_result.error.message, result=node_result.model_dump()))
            return node_result.success, node_result

        if not handler:
            end_ms = now_ms()
            node_result = NodeResult(
                success=False,
                data=None,
                error=NodeError(message=f"未识别的节点类型：{node_type}"),
                logs=[],
                raw={"error": f"未识别的节点类型：{node_type}"},
                metrics=NodeMetrics(duration_ms=end_ms - start_ms, start_time=start_ms, end_time=end_ms),
            )
            self.context.set_node_state(node_id, "failed", node_result.model_dump())
            self.logs.append(ExecutionLog(node_id=node_id, node_type=node_type, status="failed", message=node_result.error.message, result=node_result.model_dump()))
            return False, node_result

        try:
            resolved_params = resolve_params(params, self.context)
            raw_result = await call_node_handler(handler, resolved_params, self.context)
        except Exception as error:
            raw_result = {"error": format_error_message(error)}

        end_ms = now_ms()
        node_result = build_node_result(node_type, raw_result if isinstance(raw_result, dict) else {"result": raw_result}, start_ms, end_ms)
        node_status = "success" if node_result.success else "failed"

        self.context.set_node_state(node_id, node_status, node_result.model_dump())

        if node_type == "page_crawl" and isinstance(node_result.raw, dict):
            html = node_result.raw.get("html")
            if html:
                self.context.set("last_html", html)
        if node_type == "http_request" and isinstance(node_result.raw, dict):
            body = node_result.raw.get("body")
            if body is not None:
                self.context.set("last_body", body)

        self.logs.append(
            ExecutionLog(
                node_id=node_id,
                node_type=node_type,
                status=node_status,
                message=build_success_message(node_type, node_result) if node_result.success else node_result.error.message,
                result=node_result.model_dump(),
            )
        )

        if node_type == "data_store" and node_result.success and isinstance(node_result.raw, dict):
            stored_data = node_result.raw.get("data")
            if isinstance(stored_data, list):
                self.results.extend(stored_data)
            elif stored_data is not None:
                self.results.append(stored_data)

        return node_result.success, node_result

    async def run(self) -> Dict[str, Any]:
        self.context.set_status("running")
        try:
            for node_id in self._topological_sort():
                node = self.nodes[node_id]
                success, node_result = await self._execute_node(node)
                if not success and node.get("type") not in ["if_condition", "for_each"]:
                    self.context.set_status("failed")
                    return {
                        "status": "failed",
                        "logs": self.logs,
                        "data": self.results,
                        "error": node_result.error.message,
                        "context": self.context.to_run_context(),
                    }

            self.context.set_status("completed")
            return {
                "status": "completed",
                "logs": self.logs,
                "data": self.results,
                "context": self.context.to_run_context(),
            }
        finally:
            self.context.set_current_node(None)
            await self.context.close()
