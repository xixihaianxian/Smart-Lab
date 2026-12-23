from fastapi import APIRouter,File,UploadFile,HTTPException,status,Depends
from sqlalchemy.engine import Row
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession
import os
from utils import tools
from pathlib import Path
from dotenv import load_dotenv
import secrets
from shutil import copyfileobj
from tempfile import NamedTemporaryFile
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
    name=secrets.token_hex(nbytes=16)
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

# 管理员按邮箱上传目标用户的头像
@router.put("/avatar")
async def upload_avatar(
        email: str,
        file: UploadFile = File(...),
        user: Row[Any] = Depends(token_validation.identity_validation),
        database: AsyncSession = Depends(database_connection.get_db),
):
    backend_dir = Path(__file__).resolve().parents[1]
    origin_name = os.path.basename(file.filename or "")
    suffix = Path(origin_name).suffix.lower()
    config = tools.load_yaml(path=backend_dir / "config" / "config.yaml")
    if suffix not in config["allow_extensions"]["image"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="unsupported avatar image type")

    image_size = file.size
    max_image_size = int(os.environ["MAX_IMAGE_SIZE"]) * 1024 * 1024
    if image_size is None or not 0 < image_size <= max_image_size:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid avatar image size")

    try:
        old_avatar = await uploads.email_to_avatar(email=email, database=database)
    except NoResultFound as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="target user not found") from exc

    upload_dir = (backend_dir / os.environ["UPLOAD_DIR"]).resolve()
    if not upload_dir.is_relative_to(backend_dir / "static"):
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="invalid avatar upload directory")
    new_avatar = upload_dir / f"{secrets.token_hex(16)}{suffix}"
    staged_avatar = None
    try:
        upload_dir.mkdir(parents=True, exist_ok=True)
        # 先暂存新文件，防止读取或写入失败时误删旧头像。
        with NamedTemporaryFile(dir=upload_dir, suffix=".tmp", delete=False) as staged:
            staged_avatar = Path(staged.name)
            copyfileobj(file.file, staged)

        staged_avatar.replace(new_avatar)
    except OSError as exc:
        logger.exception("Could not replace target user's avatar file")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="avatar upload failed") from exc
    finally:
        if staged_avatar is not None:
            try:
                staged_avatar.unlink(missing_ok=True)
            except OSError:
                logger.warning("Could not clean up staged avatar", exc_info=True)

    # 新头像已写入正式位置，再尝试清理旧文件。
    if old_avatar:
        try:
            old_path = backend_dir / old_avatar.lstrip("/")
            resolved_old_path = old_path.resolve()
            if resolved_old_path == new_avatar:
                logger.warning("Skipped old avatar pointing to the new file")
            elif resolved_old_path.is_relative_to(upload_dir) and resolved_old_path != upload_dir:
                old_path.unlink(missing_ok=True)
            else:
                logger.warning("Skipped old avatar outside upload directory")
        except (OSError, RuntimeError, ValueError):
            logger.warning("New avatar uploaded, but old avatar could not be removed", exc_info=True)

    return tools.serialization_response(
        status=status.HTTP_200_OK,
        message="success",
        data=upload.FileResponse(
            origin_name=origin_name,
            size=image_size,
            file_path="/" + new_avatar.relative_to(backend_dir).as_posix(),
        ),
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