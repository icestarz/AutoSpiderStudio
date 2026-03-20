from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from plugins.plugin_manager import delete_plugin, get_plugin_nodes, load_plugins, write_plugin_file
from workers.node_registry import test_database_connection

router = APIRouter(prefix="/api/plugins", tags=["plugins"])


class PluginNodePayload(BaseModel):
    type: str = Field(..., min_length=1)
    label: str = Field(..., min_length=1)
    icon: str = "ri:shapes-line"
    color: str = "#0ea5e9"
    category: str = "custom"
    description: str = ""
    engine: str = "js"
    code: str = ""
    fields: List[Dict[str, Any]] = Field(default_factory=list)
    defaults: Dict[str, Any] = Field(default_factory=dict)


class DatabaseTestPayload(BaseModel):
    dbType: str = "sqlite"
    databaseAddress: str = "./data/autospider_outputs.db"
    host: str = "127.0.0.1"
    port: int | None = None
    databaseName: str = "autospider"
    username: str = ""
    password: str = ""


@router.get("/nodes")
async def list_plugin_nodes() -> List[Dict[str, Any]]:
    load_plugins()
    return get_plugin_nodes()


@router.post("/nodes")
async def create_plugin_node(payload: PluginNodePayload) -> Dict[str, Any]:
    return write_plugin_file(payload.model_dump())


@router.put("/nodes/{node_type}")
async def update_plugin_node(node_type: str, payload: PluginNodePayload) -> Dict[str, Any]:
    payload_dict = payload.model_dump()
    payload_dict["type"] = node_type
    return write_plugin_file(payload_dict)


@router.delete("/nodes/{node_type}")
async def remove_plugin_node(node_type: str) -> Dict[str, str]:
    if not delete_plugin(node_type):
        raise HTTPException(status_code=404, detail="插件节点不存在")
    return {"message": "插件节点已删除"}


@router.post("/nodes/reload")
async def reload_plugin_nodes() -> List[Dict[str, Any]]:
    return load_plugins()


@router.post("/test-database")
async def test_plugin_database(payload: DatabaseTestPayload) -> Dict[str, Any]:
    return test_database_connection(
        db_type=payload.dbType,
        database_address=payload.databaseAddress,
        host=payload.host,
        port=payload.port,
        database_name=payload.databaseName,
        username=payload.username,
        password=payload.password,
    )
