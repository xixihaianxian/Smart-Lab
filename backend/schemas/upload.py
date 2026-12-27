from pydantic import BaseModel,Field,ConfigDict
from typing import Optional

class FileResponse(BaseModel):
    origin_avatar:Optional[str]=Field(serialization_alias="originAvatar",validation_alias="originAvatar")
    size:int=Field(serialization_alias="size",validation_alias="size")
    upload_token:str=Field(serialization_alias="uploadToken",validation_alias="uploadToken")
    file_path:str=Field(serialization_alias="filePath",validation_alias="filePath")
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )

class PasswordRequest(BaseModel):
    old_password:str=Field(
        serialization_alias="oldPassword",
        validation_alias="oldPassword"
    )
    new_password:str=Field(
        serialization_alias="newPassword",
        validation_alias="newPassword"
    )
    confirm_password:str=Field(
        serialization_alias="confirmPassword",
        validation_alias="confirmPassword"
    )
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )