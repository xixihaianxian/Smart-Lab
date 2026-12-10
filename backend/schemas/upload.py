from pydantic import BaseModel,Field,ConfigDict

class FileResponse(BaseModel):
    origin_name:str=Field(serialization_alias="originName",validation_alias="originName")
    size:int=Field(serialization_alias="size",validation_alias="size")
    file_path:str=Field(serialization_alias="filePath",validation_alias="filePath")
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )