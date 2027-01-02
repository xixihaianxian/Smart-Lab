from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.engine import Row
from sqlalchemy import select,func,and_,delete
from typing import Optional,List
from entity import labs
from schemas import lab as laboratory_schema
from dotenv import load_dotenv
from fastapi import UploadFile,HTTPException,status
from utils import tools,load_logger
from pathlib import Path
from dotenv import load_dotenv
import os
import secrets
import shutil

load_dotenv()

logger=load_logger.logger_bar()

async def poster_upload(lab_name:str,location:str,image:UploadFile):
    backend=Path(__file__).parents[1].resolve()
    config=tools.load_yaml(path=backend/"config"/"config.yaml")
    image_allow_extensions=config["allow_extensions"]["image"]
    # 判断图片文件是否命名
    if not image.filename:
        logger.error(f"image filename not provided")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The image has no name"
        )
    image_extension=os.path.splitext(os.path.basename(image.filename))[1].lower()
    # 判断文件后缀符不符合要求
    if image_extension not in image_allow_extensions:
        logger.error(f"image file extension is {image_extension}, doesn't meet the requirements")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The image file extension is invalid"
        )
    else:
        # 判断大小是否符合标准
        image_limit_size=int(os.environ["MAX_IMAGE_SIZE"])*1024*1024
        if image.size > image_limit_size:
            logger.error(f"image file size exceeds {os.environ['MAX_IMAGE_SIZE']} MB")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"The image file size exceeds {os.environ['MAX_IMAGE_SIZE']} MB"
            )
    # 创建新名称
    new_path=secrets.token_hex(nbytes=16)+image_extension
    # 存储目录
    save_dir=backend/os.environ["LAB_POSTER"]/location/lab_name
    save_dir.mkdir(parents=True, exist_ok=True)
    image_path=save_dir/new_path
    try:
        with open(image_path,"wb") as f:
            for chunk in image.file:
                f.write(chunk)
        logger.info(f"image file saved to {image_path}")
        return "/"+image_path.relative_to(backend).as_posix()
    except Exception as error:
        logger.error(f"image save failed {error}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"image save failed"
        )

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

async def add_lab(request:laboratory_schema.LabAddRequest,database:AsyncSession,poster:Optional[UploadFile]):
    # 判断输入的时间是否符合要求
    if request.close_time<request.open_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"open_time should be less than close_time",
        )
    # 保存海报
    if poster is None:
        lab=labs.Labs(**request.model_dump())
    else:
        poster_path=await poster_upload(lab_name=request.lab_name,location=request.location,image=poster)
        lab=labs.Labs(**request.model_dump())
        lab.poster=poster_path
    # 根lab_name和location判断实验室是否存在
    stmt=select(
        labs.Labs.id
    ).where(
        and_(
            labs.Labs.lab_name == request.lab_name,
            labs.Labs.location==request.location
        )
    )
    result=await database.execute(statement=stmt)
    if result.scalar_one_or_none() is None:
        try:
            database.add(lab)
            await database.commit()
            return lab
        except Exception as error:
            await database.rollback()
            logger.error(f"add lab error,{error}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"add lab error"
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="lab already exists"
        )

def delete_poster(posters:List[Optional[str]]):
    backend=Path(__file__).parents[1].resolve()
    for poster in posters:
        if poster:
            poster_path=backend/poster.strip("/")
            tools.remove_directory(directory=poster_path.parents[0])
            # 分析地址目录下是否为空
            if tools.is_dir_empty(str(poster_path.parents[1])):
                tools.remove_directory(directory=poster_path.parents[1])
        else:
            continue

async def delete_lab(ids:List[int],database:AsyncSession):
    # 获取海报查询
    stmt=select(
        labs.Labs.poster
    ).where(
        labs.Labs.id.in_(ids)
    )
    result=await database.execute(statement=stmt)
    posters=result.scalars().all()
    # 获取id查询
    stmt=delete(
        labs.Labs
    ).where(
        labs.Labs.id.in_(ids)
    )
    try:
        result=await database.execute(statement=stmt)
        await database.commit()
        # 删除海报
        delete_poster(posters)
        return result.rowcount
    except Exception as error:
        await database.rollback()
        logger.error(f"delete lab error,{error}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"delete lab error"
        )