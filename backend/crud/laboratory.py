from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.engine import Row
from sqlalchemy import select,func
from typing import Optional
from entity import labs
from schemas import lab as laboratory_schema

async def fetch_lab_directory(page,page_size,request:laboratory_schema.LabDisplayRequest,database:AsyncSession):
    schedules = (
        select(
            labs.LaboratorySchedules.lab_id,
            labs.LaboratorySchedules.schedule_date,
            labs.LaboratorySchedules.status.label("notice_status"),
            labs.LaboratorySchedules.open_time.label("notice_open_time"),
            labs.LaboratorySchedules.close_time.label("notice_close_time"),
            labs.LaboratorySchedules.reason,
        )
        .where(
            func.datediff(
                labs.LaboratorySchedules.schedule_date,
                request.current_datetime, # 用户选中的时间
            ).between(0, 2)
        )
        .cte("schedules")
    )
    if request.keyword is not None:
        stmt = (
            select(labs.Labs, schedules)
            .outerjoin(schedules, labs.Labs.id == schedules.c.lab_id)
            .where(labs.Labs.lab_name.like(f"%{request.keyword}%"))
            .limit(page_size)
            .offset((page-1)*page_size)
        )
    else:
        stmt = (
            select(labs.Labs, schedules)
            .outerjoin(schedules, labs.Labs.id == schedules.c.lab_id)
            .limit(page_size)
            .offset((page - 1) * page_size)
        )
    result=await database.execute(statement=stmt)
    data=result.mappings().all()
    return data