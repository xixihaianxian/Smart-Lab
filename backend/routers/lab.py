from fastapi import APIRouter,Depends,status,UploadFile,File
from fastapi.exceptions import HTTPException
from typing import Optional,Any
from utils import tools,database_connection,token_validation
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.engine import Row
from crud import laboratory
from schemas import lab as laboratory_schema
from entity import labs

router=APIRouter(prefix="/api/lab",tags=["lab"])

# 展示实验室列表接口
@router.post(path="/display")
async def lab_display(
        page:int,
        page_size:int,
        request:laboratory_schema.LabDisplayRequest,
        database:AsyncSession=Depends(database_connection.get_db),
        user:Row[Any]=Depends(token_validation.token2user)
):
    result=await laboratory.fetch_lab_directory(page,page_size,request,database)
    if len(result)!=0:
        display=list()
        for row in result:
            lab = row[labs.Labs]
            lab=laboratory_schema.LabResponse.model_validate(lab)
            notice=None
            schedule_date = row["schedule_date"]
            if schedule_date is not None:
                notice_status = tools.status_judgment(
                    start_time=row["notice_open_time"],
                    close_time=row["notice_close_time"],
                    notice_status=row["notice_status"],
                    default_status=lab.status,
                    schedule_date=schedule_date,
                )
                notice=laboratory_schema.NoticeResponse(
                    schedule_date=schedule_date,
                    notice_status=notice_status,
                    notice_open_time=row["notice_open_time"],
                    notice_close_time=row["notice_close_time"],
                    reason=row["reason"],
                )
            else:
                # 更新status
                lab.status=tools.status_judgment(
                    start_time=lab.open_time,
                    close_time=lab.close_time,
                    default_status=lab.status,
                    notice_status=None,
                )
            display.append(laboratory_schema.LabItem(lab=lab,notice=notice))
        response=laboratory_schema.LabDisplayResponse(display=display)
        return tools.serialization_response(
            status=status.HTTP_200_OK,
            message="success",
            data=response
        )
    else:
        return tools.serialization_response(
            status=status.HTTP_200_OK,
            message="success",
            data=dict(),
        )

# 添加实验室接口
@router.post(path="/add")
async def lab_add(
        request:laboratory_schema.LabAddRequest,
        poster:Optional[UploadFile]=File(default=None),
        user:Row[Any]=Depends(token_validation.identity_validation),
        database:AsyncSession=Depends(database_connection.get_db),
):
    pass