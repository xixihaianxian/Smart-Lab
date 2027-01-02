from pydantic import BaseModel,Field,ConfigDict
from typing import Optional,List
from datetime import time,date

# 实验室的基本信息
class LabResponse(BaseModel):
    id:int=Field(serialization_alias="id",validation_alias="id")
    lab_name:str=Field(serialization_alias="labName",validation_alias="labName")
    location:str=Field(serialization_alias="location",validation_alias="location")
    capacity:int=Field(serialization_alias="capacity",validation_alias="capacity")
    open_time:time=Field(serialization_alias="openTime",validation_alias="openTime")
    close_time:time=Field(serialization_alias="closeTime",validation_alias="closeTime")
    description:Optional[str]=Field(serialization_alias="description",validation_alias="description")
    poster:Optional[str]=Field(serialization_alias="poster",validation_alias="poster",default=None)
    status:str=Field(serialization_alias="status",validation_alias="status")
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )

# 注意事项
class NoticeResponse(BaseModel):
    schedule_date:date=Field(serialization_alias="scheduleDate",validation_alias="scheduleDate")
    notice_status:str=Field(serialization_alias="noticeStatus",validation_alias="noticeStatus")
    notice_open_time:Optional[time]=Field(serialization_alias="noticeOpenTime",validation_alias="noticeOpenTime")
    notice_close_time:Optional[time]=Field(serialization_alias="noticeCloseTime",validation_alias="noticeCloseTime")
    reason:Optional[str]=Field(serialization_alias="reason",validation_alias="reason")
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )

# 单个实验室信息
class LabItem(BaseModel):
    lab:LabResponse=Field(serialization_alias="lab",validation_alias="lab")
    notice:Optional[NoticeResponse]=Field(serialization_alias="notice",validation_alias="notice",default=None)
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )

# 实验室信息展示
class LabDisplayResponse(BaseModel):
    display:List[LabItem]=Field(serialization_alias='display',validation_alias='display')
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )

# 实验室信息展示请求
class LabDisplayRequest(BaseModel):
    keyword:Optional[str]=Field(serialization_alias="keyWord",validation_alias="keyWord",default=None)
    current_datetime:date=Field(serialization_alias="currentDateTime",validation_alias="currentDateTime")
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True,
    )

# 实验室添加请求
class LabAddRequest(BaseModel):
    lab_name:str=Field(serialization_alias="labName",validation_alias="labName")
    location:str=Field(serialization_alias="location",validation_alias="location")
    capacity:int=Field(serialization_alias="capacity",validation_alias="capacity")
    open_time:time=Field(serialization_alias="openTime",validation_alias="openTime")
    close_time:time=Field(serialization_alias="closeTime",validation_alias="closeTime")
    description:Optional[str]=Field(serialization_alias="description",validation_alias="description")
    status:str=Field(serialization_alias="status",validation_alias="status")
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )

# 实验室删除请求
class LabDeleteRequest(BaseModel):
    id:List[int]=Field(serialization_alias="id",validation_alias="id")
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )