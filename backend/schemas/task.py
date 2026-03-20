from pydantic import BaseModel, Field
from typing import Optional, Any, Dict, List
from datetime import datetime
from enum import Enum

class NodeType(str, Enum):
    HTTP_REQUEST = "http_request"
    PAGE_CRAWL = "page_crawl"
    DATA_EXTRACT = "data_extract"
    JS_EXECUTE = "js_execute"
    IF_CONDITION = "if_condition"
    LOOP = "loop"
    PAGINATION_LOOP = "pagination_loop"
    DETAIL_LOOP = "detail_loop"
    DATA_STORE = "data_store"
    LOG = "log"

class TaskStatus(str, Enum):
    DRAFT = "draft"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"

class NodeConfig(BaseModel):
    type: NodeType
    params: Dict[str, Any] = {}
    
    class Config:
        use_enum_values = True

class FlowNode(BaseModel):
    id: str
    type: NodeType
    position: Dict[str, float]
    data: Dict[str, Any] = {}
    
    class Config:
        use_enum_values = True

class FlowEdge(BaseModel):
    id: str
    source: str
    target: str
    sourceHandle: Optional[str] = None
    targetHandle: Optional[str] = None
    label: Optional[str] = None

class SpiderTask(BaseModel):
    id: Optional[int] = None
    name: str
    description: Optional[str] = None
    flow_data: Dict[str, List] = {"nodes": [], "edges": []}
    schedule_enabled: bool = False
    schedule_config: Dict[str, Any] = Field(default_factory=dict)
    recent_run_at: Optional[datetime] = None
    next_run_time: Optional[datetime] = None
    status: TaskStatus = TaskStatus.DRAFT
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        use_enum_values = True

class SpiderTaskCreate(BaseModel):
    name: str
    description: Optional[str] = None
    flow_data: Dict[str, List] = {"nodes": [], "edges": []}
    schedule_enabled: bool = False
    schedule_config: Dict[str, Any] = Field(default_factory=dict)

class SpiderTaskUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    flow_data: Optional[Dict[str, List]] = None
    schedule_enabled: Optional[bool] = None
    schedule_config: Optional[Dict[str, Any]] = None
    status: Optional[TaskStatus] = None

class ExecutionLog(BaseModel):
    node_id: str
    node_type: str
    status: str
    message: Optional[str] = None
    result: Optional[Dict[str, Any]] = None


class NodeError(BaseModel):
    code: Optional[str] = None
    message: Optional[str] = None
    stack: Optional[str] = None


class NodeLogEntry(BaseModel):
    level: str = "info"
    message: str
    time: int


class NodeMetrics(BaseModel):
    duration_ms: int = 0
    start_time: int = 0
    end_time: int = 0


class NodeResult(BaseModel):
    success: bool
    data: Any = None
    error: NodeError = Field(default_factory=NodeError)
    logs: List[NodeLogEntry] = Field(default_factory=list)
    raw: Any = None
    metrics: NodeMetrics = Field(default_factory=NodeMetrics)


class NodeExecutionState(BaseModel):
    status: str
    result: Optional[NodeResult] = None


class RunCurrentState(BaseModel):
    node_id: Optional[str] = None


class RunContext(BaseModel):
    run_id: str
    status: str
    nodes: Dict[str, NodeExecutionState] = Field(default_factory=dict)
    order: List[str] = Field(default_factory=list)
    current: RunCurrentState = Field(default_factory=RunCurrentState)
    globals: Dict[str, Any] = Field(default_factory=dict)

class ExecutionResult(BaseModel):
    task_id: int
    status: str
    logs: List[ExecutionLog] = Field(default_factory=list)
    data: List[Dict[str, Any]] = Field(default_factory=list)
    error: Optional[str] = None
    context: Optional[RunContext] = None
