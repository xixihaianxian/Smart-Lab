from fastapi import APIRouter,File,UploadFile,HTTPException,status,Depends
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import AsyncSession
import os
from utils import tools
from pathlib import Path
from dotenv import load_dotenv
import secrets
from schemas import upload
from typing import Optional,Any
from utils import token_validation,database_connection,load_logger,tools
from crud import uploads

root=Path("__file__").parent.parent

logger=load_logger.logger_bar()

load_dotenv(dotenv_path=root/".env")

router=APIRouter(
    prefix="/api/upload",
    tags=["manage"]
)

# 文件上传接口
@router.put("/file")
async def upload_file(
        file:UploadFile=File(...),
        user:Row[Any]=Depends(token_validation.token2user),
        database:AsyncSession=Depends(database_connection.get_db)):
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
    config_path=root.joinpath("config","config.yaml")
    config=tools.load_yaml(path=config_path)
    allow_extensions=config["allow_extensions"]
    image_extensions=allow_extensions["image"]
    document_extensions=allow_extensions["document"]
    # 判断配置是否符合要求
    if suffix not in image_extensions+document_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"not support image type {suffix}"
        )
    # 图片大小的检验
    if suffix in image_extensions:
        image_size=file.size
        max_image_file=int(os.environ["MAX_IMAGE_SIZE"])*1024*1024
        if image_size > max_image_file:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"image size limit {max_image_file}"
            )
    # 文档大小验证
    if suffix in document_extensions:
        document_size=file.size
        max_document_size=int(os.environ["MAX_FILE_SIZE"])*1024*1024
        if document_size > max_document_size:
            return HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"document size limit {max_document_size}"
            )
    # 设置唯一的文件名称
    name=secrets.token_hex(nbytes=4)
    name=name+suffix
    file_path=root.joinpath(os.environ["UPLOAD_DIR"],name).as_posix()
    # 判断用户本来有没有头像
    avatar=await uploads.email_to_avatar(email=user.email,database=database)
    # 用户原本有头像
    if avatar is not None:
        try:
            origin_avatar=root.joinpath(avatar.strip("/"))
            os.remove(origin_avatar)
            logger.debug(f"origin avatar deleted")
        except FileNotFoundError:
            logger.debug(f"origin avatar not exist")
        except PermissionError:
            logger.debug(f"No permission (file may be occupied or read-only)")
    # 保存
    with open(file_path,"wb") as f:
        for chunk in file.file:
            f.write(chunk)
    return tools.serialization_response(
        status=status.HTTP_200_OK,
        message="success",
        data=upload.FileResponse(
            origin_name=origin_name,
            size=file.size,
            file_path="/"+str(file_path),
        )
    )

# 密码修改的接口
@router.put("/password")
async def upload_password(
        request:upload.PasswordRequest,
        user:Row[Any]=Depends(token_validation.token2user),
        database:AsyncSession=Depends(database_connection.get_db),
):
    email=user.email
    logger.debug(f"input old password is {request.old_password}")
    hash_old_password=await uploads.email_to_password(email=email,database=database)
    verify_result=tools.verify_password(request.old_password,hash_old_password)
    # 密码输入正确
    if verify_result:
        logger.debug(f"verify success, old password: {request.old_password}")
        # 判断旧密码和新密码是否相等
        if request.old_password==request.new_password:
            logger.debug(f"old password equal new password")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"old password not equal new password"
            )
        else:
            # 密码确认是否正确
            if request.new_password!=request.confirm_password:
                logger.debug(f"the two passwords you entered don’t match")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="confirm password not equal new password"
                )
            else:
                new_hash_password=tools.hash_password(password=request.new_password)
                # 更新密码
                await uploads.update_password(email=email,password=new_hash_password,database=database)
                return tools.serialization_response(
                    status=status.HTTP_200_OK,
                    message="success",
                    data={
                        "old password":request.old_password,
                    }
                )
    # 密码输入错误
    else:
        logger.debug(f"verify password failed")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"verify password failed"
        )