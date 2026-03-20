from __future__ import annotations

from typing import Any
from datetime import datetime

from sqlalchemy import select

from core.database import async_session_maker
from models.task import Task
from schemas.task import TaskStatus
from workers.spider_runner import SpiderRunner


async def run_task_by_id(task_id: int) -> dict[str, Any]:
    async with async_session_maker() as session:
        task = await session.get(Task, task_id)
        if not task:
            return {"status": "failed", "error": "任务不存在"}

        task.status = TaskStatus.RUNNING
        await session.commit()

        flow_data = task.flow_data if isinstance(task.flow_data, dict) else {"nodes": [], "edges": []}
        runner = SpiderRunner(flow_data)
        result = await runner.run()

        task.status = TaskStatus.COMPLETED if result.get("status") == "completed" else TaskStatus.FAILED
        task.recent_run_at = datetime.utcnow()
        await session.commit()
        return result


async def list_schedulable_tasks() -> list[Task]:
    async with async_session_maker() as session:
        result = await session.execute(select(Task).where(Task.schedule_enabled == True))
        return list(result.scalars().all())
