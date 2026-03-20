from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, List
from core.database import get_db
from core.scheduler import get_task_next_run_time, remove_task_schedule, sync_task_schedule
from schemas.task import SpiderTask, SpiderTaskCreate, SpiderTaskUpdate, ExecutionResult, TaskStatus
from services.task_service import TaskService
from workers.spider_runner import SpiderRunner

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def serialize_task(task) -> SpiderTask:
    task_data = {
        "id": task.id,
        "name": task.name,
        "description": task.description,
        "flow_data": task.flow_data if isinstance(task.flow_data, dict) else {"nodes": [], "edges": []},
        "schedule_enabled": bool(task.schedule_enabled),
        "schedule_config": task.schedule_config if isinstance(task.schedule_config, dict) else {},
        "recent_run_at": task.recent_run_at,
        "next_run_time": get_task_next_run_time(task.id),
        "status": task.status,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
    }
    return SpiderTask(**task_data)

@router.get("", response_model=List[SpiderTask])
async def list_tasks(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    service = TaskService(db)
    tasks = await service.get_tasks(skip, limit)
    return [serialize_task(task) for task in tasks]

@router.get("/{task_id}", response_model=SpiderTask)
async def get_task(task_id: int, db: AsyncSession = Depends(get_db)):
    service = TaskService(db)
    task = await service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return serialize_task(task)

@router.post("", response_model=SpiderTask)
async def create_task(task_data: SpiderTaskCreate, db: AsyncSession = Depends(get_db)):
    service = TaskService(db)
    task = await service.create_task(task_data)
    await sync_task_schedule(task)
    return serialize_task(task)

@router.put("/{task_id}", response_model=SpiderTask)
async def update_task(task_id: int, task_data: SpiderTaskUpdate, db: AsyncSession = Depends(get_db)):
    service = TaskService(db)
    task = await service.update_task(task_id, task_data)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    await sync_task_schedule(task)
    return serialize_task(task)

@router.delete("/{task_id}")
async def delete_task(task_id: int, db: AsyncSession = Depends(get_db)):
    service = TaskService(db)
    if not await service.delete_task(task_id):
        raise HTTPException(status_code=404, detail="任务不存在")
    remove_task_schedule(task_id)
    return {"message": "任务已删除"}

@router.post("/{task_id}/run", response_model=ExecutionResult)
async def run_task(task_id: int, db: AsyncSession = Depends(get_db)):
    service = TaskService(db)
    task = await service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    await service.update_status(task_id, TaskStatus.RUNNING)
    
    flow_data: dict[str, Any] = task.flow_data if isinstance(task.flow_data, dict) else {"nodes": [], "edges": []}
    runner = SpiderRunner(flow_data)
    result = await runner.run()
    
    status = TaskStatus.COMPLETED if result["status"] == "completed" else TaskStatus.FAILED
    await service.update_status(task_id, status)
    
    return ExecutionResult(
        task_id=task_id,
        status=result["status"],
        logs=result.get("logs", []),
        data=result.get("data", []),
        error=result.get("error"),
        context=result.get("context"),
    )

@router.post("/{task_id}/stop")
async def stop_task(task_id: int, db: AsyncSession = Depends(get_db)):
    service = TaskService(db)
    await service.update_status(task_id, TaskStatus.PAUSED)
    return {"message": "任务已停止"}
