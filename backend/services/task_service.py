from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models.task import Task
from schemas.task import SpiderTaskCreate, SpiderTaskUpdate, TaskStatus

class TaskService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_tasks(self, skip: int = 0, limit: int = 100) -> List[Task]:
        result = await self.db.execute(select(Task).offset(skip).limit(limit))
        return result.scalars().all()
    
    async def get_task(self, task_id: int) -> Optional[Task]:
        result = await self.db.execute(select(Task).where(Task.id == task_id))
        return result.scalar_one_or_none()
    
    async def create_task(self, task_data: SpiderTaskCreate) -> Task:
        task = Task(**task_data.model_dump())
        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)
        return task
    
    async def update_task(self, task_id: int, task_data: SpiderTaskUpdate) -> Optional[Task]:
        task = await self.get_task(task_id)
        if not task:
            return None
        update_data = task_data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(task, key, value)
        await self.db.commit()
        await self.db.refresh(task)
        return task
    
    async def delete_task(self, task_id: int) -> bool:
        task = await self.get_task(task_id)
        if not task:
            return False
        await self.db.delete(task)
        await self.db.commit()
        return True
    
    async def update_status(self, task_id: int, status: TaskStatus) -> Optional[Task]:
        task = await self.get_task(task_id)
        if not task:
            return None
        task.status = status
        await self.db.commit()
        await self.db.refresh(task)
        return task
