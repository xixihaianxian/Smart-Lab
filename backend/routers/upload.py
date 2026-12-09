from fastapi import APIRouter,File,UploadFile,HTTPException,status
import os
from utils import tools
from pathlib import Path
from dotenv import load_dotenv
import secrets

root=Path("__file__").parent.parent

load_dotenv(dotenv_path=root/".env")

router=APIRouter(
    prefix="/api/upload",
    tags=["manage"]
)

@router.post("/image")
async def upload_image(file:UploadFile=File(...)):
    """
    上传图片接口
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="upload error file"
        )
    # 获取原始的文件名
    origin_name=os.path.basename(file.filename)
    # 获取后缀
    suffix=os.path.splitext(origin_name)[1].lower()
    # 获取配置
    config_path=root.joinpath("config","cconfig.yaml")
    config=tools.load_yaml(path=config_path)
    allow_extensions=config["allow_extensions"]
    image_extensions=allow_extensions["image"]
    # 判断配置是否符合要求
    if suffix not in image_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"not support image type {suffix}"
        )
    # 文件大小的检验
    image_size=file.size
    max_image_file=config["MAX_IMAGE_FILE"]
    if image_size > max_image_file:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"image size limit {max_image_file}"
        )
    # 设置唯一的文件名称
    name=secrets.token_hex(nbytes=4)
    name=name+suffix
