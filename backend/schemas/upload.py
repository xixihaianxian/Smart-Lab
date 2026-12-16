from pydantic import BaseModel,Field,ConfigDict

class FileResponse(BaseModel):
    origin_name:str=Field(serialization_alias="originName",validation_alias="originName")
    size:int=Field(serialization_alias="size",validation_alias="size")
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