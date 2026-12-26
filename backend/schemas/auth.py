from pydantic import BaseModel,Field,ConfigDict
from typing import Optional,List
from fastapi import UploadFile
from schemas.upload import FileResponse

class LoginRequest(BaseModel):
    # username:str=Field(
    #     validation_alias="userName",
    #     serialization_alias="userName",
    # )
    email:str=Field(
        validation_alias="email",
        serialization_alias="email"
    )
    password:str=Field(
        validation_alias="passWord",
        serialization_alias="passWord"
    )
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )

class RegisterRequest(BaseModel):
    username:str=Field(
        validation_alias="userName",
        serialization_alias="userName",
    )
    password:str=Field(
        validation_alias="passWord",
        serialization_alias="passWord"
    )
    email:str=Field(
        validation_alias="email",
        serialization_alias="email",
    )
    model_config=ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )

class LoginResponse(BaseModel):
    id:int=Field(
        validation_alias="id",
        serialization_alias="id",
    )
    username:str=Field(
        validation_alias="userName",
        serialization_alias="userName",
    )
    role:str=Field(
        validation_alias="role",
        serialization_alias="role",
    )
    email:Optional[str]=Field(
        validation_alias="email",
        serialization_alias="email",
    )
    phone:Optional[str]=Field(
        validation_alias="phone",
        serialization_alias="phone",
        default=None
    )
    status:Optional[str]=Field(
        serialization_alias="status",
        validation_alias="status"
    )
    avatar:Optional[str]=Field(
        validation_alias="avatar",
        serialization_alias="avatar",
    )
    model_config = ConfigDict(
        from_attributes=True, # 允许使用对象来创建示例
        populate_by_name=True # 允许使用字段名或者别名进行输入
    )

class UserUpdateRequest(BaseModel):
    username:Optional[str]=Field(
        serialization_alias="userName",
        validation_alias="userName",
        default=None,
    )
    email:Optional[str]=Field(
        validation_alias="email",
        serialization_alias="email",
        default=None,
    )
    phone:Optional[str]=Field(
        validation_alias="phone",
        serialization_alias="phone",
        default=None,
    )
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )

class UserUpdateResponse(BaseModel):
    username:Optional[str]=Field(
        serialization_alias="userName",
        validation_alias="userName",
        default=None,
    )
    email:Optional[str]=Field(
        validation_alias="email",
        serialization_alias="email",
        default=None,
    )
    phone:Optional[str]=Field(
        validation_alias="phone",
        serialization_alias="phone",
        default=None,
    )
    avatar:Optional[str]=Field(
        validation_alias="avatar",
        serialization_alias="avatar",
        default=None,
    )
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )

class UserInfo(BaseModel):
    username:str=Field(
        validation_alias="userName",
        serialization_alias="userName",
    )
    email:str=Field(
        validation_alias="email",
        serialization_alias="email",
    )
    phone:Optional[str]=Field(
        validation_alias="phone",
        serialization_alias="phone",
    )
    status:str=Field(
        validation_alias="status",
        serialization_alias="status",
        default="1",
    )
    role:str=Field(
        validation_alias="role",
        serialization_alias="role",
    )
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )

class PageResponse(BaseModel):
    users:List[UserInfo]=Field(
        validation_alias="users",
        serialization_alias="users",
    )
    total:int=Field(
        validation_alias="total",
        serialization_alias="total",
    )
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )

class Email(BaseModel):
    email:str=Field(
        validation_alias="email",
        serialization_alias="email"
    )
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )

class DeleteUserResponse(BaseModel):
    emails:List[Email]=Field(
        validation_alias="emails",
        serialization_alias="emails",
    )
    total:int=Field(
        validation_alias="total",
        serialization_alias="total"
    )
    mode:str=Field(
        serialization_alias="model",
        validation_alias="model",
        default="fast"
    )
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )

class AllUserResponse(BaseModel):
    username:str=Field(
        validation_alias="userName",
        serialization_alias="userName"
    )
    password:Optional[str]=Field(
        validation_alias="passWord",
        serialization_alias="passWord",
        default=None
    )
    email:str=Field(
        validation_alias="email",
        serialization_alias="email",
    )
    role:str=Field(
        validation_alias="role",
        serialization_alias="role",
    )
    phone:Optional[str]=Field(
        validation_alias="phone",
        serialization_alias="phone",
    )
    avatar:Optional[str]=Field(
        validation_alias="avatar",
        serialization_alias="avatar",
    )
    status:str=Field(
        validation_alias="status",
        serialization_alias="status",
    )
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )

class ReviseUserResponse(BaseModel):
    username: Optional[str] = Field(
        validation_alias="userName",
        serialization_alias="userName",
        default=None
    )
    password: Optional[str] = Field(
        validation_alias="passWord",
        serialization_alias="passWord",
        default=None
    )
    email: str = Field(
        validation_alias="email",
        serialization_alias="email",
    )
    role: Optional[str] = Field(
        validation_alias="role",
        serialization_alias="role",
        default=None
    )
    phone: Optional[str] = Field(
        validation_alias="phone",
        serialization_alias="phone",
        default=None
    )
    avatar: Optional[FileResponse] = Field(
        validation_alias="avatar",
        serialization_alias="avatar",
        default=None
    )
    status: Optional[str] = Field(
        validation_alias="status",
        serialization_alias="status",
        default=None
    )
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )