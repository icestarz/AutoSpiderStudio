from __future__ import annotations

from typing import Any
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from models.task import Task
from services.task_runner_service import list_schedulable_tasks, run_task_by_id


scheduler = AsyncIOScheduler()


def _job_id(task_id: int) -> str:
    return f"spider-task-{task_id}"


def _build_trigger(schedule_config: dict[str, Any]):
    schedule_type = schedule_config.get("type", "interval")
    if schedule_type == "daily":
        daily_time = str(schedule_config.get("daily_time", "09:30"))
        hour, minute = daily_time.split(":")
        return CronTrigger(hour=int(hour), minute=int(minute))
    if schedule_type == "cron":
        expression = str(schedule_config.get("cron_expression", "0 */2 * * *"))
        parts = expression.split()
        if len(parts) != 5:
            raise ValueError("Cron 表达式格式错误，应为 5 段")
        minute, hour, day, month, day_of_week = parts
        return CronTrigger(minute=minute, hour=hour, day=day, month=month, day_of_week=day_of_week)
    interval_minutes = int(schedule_config.get("interval_minutes", 30) or 30)
    return IntervalTrigger(minutes=interval_minutes)


def register_task_schedule(task_id: int, schedule_config: dict[str, Any]) -> None:
    remove_task_schedule(task_id)
    trigger = _build_trigger(schedule_config)
    scheduler.add_job(run_task_by_id, trigger=trigger, args=[task_id], id=_job_id(task_id), replace_existing=True)


def remove_task_schedule(task_id: int) -> None:
    job = scheduler.get_job(_job_id(task_id))
    if job:
        scheduler.remove_job(_job_id(task_id))


async def sync_task_schedule(task: Task | None) -> None:
    if not task:
        return
    if task.schedule_enabled and isinstance(task.schedule_config, dict):
        register_task_schedule(task.id, task.schedule_config)
    else:
        remove_task_schedule(task.id)


async def bootstrap_scheduler() -> None:
    if not scheduler.running:
        scheduler.start()
    tasks = await list_schedulable_tasks()
    for task in tasks:
        if isinstance(task.schedule_config, dict):
            register_task_schedule(task.id, task.schedule_config)


async def shutdown_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)


def get_task_next_run_time(task_id: int) -> datetime | None:
    job = scheduler.get_job(_job_id(task_id))
    return job.next_run_time if job else None
