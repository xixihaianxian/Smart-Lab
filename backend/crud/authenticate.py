from cryptography.exceptions import InvalidTag
from sqlalchemy import update,select,text,and_,delete
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import AsyncSession
from schemas import auth
from entity.user import Users
from typing import Union,Any,Optional
from utils import tools
from fastapi import HTTPException,status
from typing import Dict,Sequence,List
from fastapi import UploadFile,File
from schemas import auth
from pathlib import Path
from dotenv import load_dotenv
import os
import re
import shutil

load_dotenv()

#日志设置
logger=tools.load_logger.logger_bar()

async def login_auth(response:auth.LoginRequest,database:AsyncSession):
    # 获取登录时的用户姓名或者密码
    password=response.password
    email=response.email
    # 查询
    stmt=select(
        Users
    ).where(
        Users.email==email
    )
    result=await database.execute(
        statement=stmt
    )
    user_info=result.scalar_one_or_none()
    # 用户没有注册
    if user_info is None:
        return user_info
    else:
        # 验证密码是否正确
        hashed_password=user_info.password
        result=tools.verify_password(hashed_password=hashed_password,password=password)
        # 密码正确返回用户数据
        if result:
            return user_info
        # 密码错误返回None
        else:
            return None

# 根据user_id获取user信息（仅仅获取email，username，status三个信息）
async def user_by_id(user_id:int,database:AsyncSession):
    stmt=select(
        Users.email,
        Users.username,
        Users.status,
        Users.role,
    ).where(
        Users.id==user_id
    )
    result=await database.execute(
        statement=stmt
    )
    user=result.first()
    return user

# 插入数据
async def register_user(response:auth.RegisterRequest,database:AsyncSession)->Dict[str, str]:
    """插入用户数据，注册"""
    email=response.email
    stmt=select(
        Users.username,
        Users.role
    ).where(
        Users.email==email
    )
    result=await database.execute(statement=stmt)
    user=result.first()
    # 判断用户是否存在
    if user is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    else:
        # 密码加密
        password=tools.hash_password(response.password)
        new_user=Users(
            username=response.username,
            email=response.email,
            password=password
        )
        # 数据插入
        database.add(new_user)
        try:
            # 用户注册成功
            await database.commit()
            await database.flush()
            logger.debug(f"user register success")
            return {
                "username":new_user.username
            }
        except Exception as error:
            # 插入数据失败
            await database.rollback()
            # 错误日志
            logger.debug(f"user register fail, {error}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="server abnormal"
            )

# 根据email获取用户信息
async def email_by_user(user:Row[Any],database:AsyncSession):
    email=user.email
    stmt=select(
        Users
    ).where(
        Users.email==email
    )
    result=await database.execute(statement=stmt)
    user=result.scalar_one_or_none()
    return user

# 更新用户信息
async def update_user(
        user:Row[Any],
        database:AsyncSession,
        update_info:auth.UserUpdateRequest,
        avatar:Optional[Dict[str,Any]],
)->Dict[str, Any]:
    """
    Args:
        user: 用户的基本信息
        database: 数据库信息
        update_info: 需要更新的用户信息
        avatar: 更新之后的头像数据
    """
    backend_dir = Path(__file__).resolve().parents[1]
    origin_email=user.email
    update_info=update_info.model_dump(
        exclude_none=True,
        exclude_unset=True
    )
    # email修改标志
    if update_info.get("email") is None:
        email_change=False
    else:
        email_change=True
    # 判断avatar是否更新
    if avatar is None:
        # 头像没更改，但是用户email修改了
        if email_change:
            origin_info=await email_to_all_info(email=origin_email,database=database)
            origin_avatar=origin_info.avatar
            # 之前没头像，不处理
            if origin_avatar is None:
                pass
            # 之前就有头像，修改目录名
            else:
                oneself_dir_name=tools.email_to_uuid(email=update_info["email"])
                origin_dir_name=os.path.dirname(origin_avatar).strip("/")
                origin_dir=backend_dir/origin_dir_name
                oneself_dir=backend_dir / os.environ["AVATAR_DIR"] / oneself_dir_name
                # 修改目录名称
                origin_dir.replace(oneself_dir)
                update_info["avatar"]="/"+oneself_dir.relative_to(backend_dir).as_posix()+"/"+os.path.basename(origin_avatar)
    else:
        if tools.decrypt_field(avatar["upload_token"]).split(",")[0]!=origin_email:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid or missing staged avatar")
        file_name=avatar["file_path"]
        # 将头像从暂存区移动到指定位置
        tem_path=backend_dir/file_name.lstrip("/")
        avatar_dir=backend_dir/os.environ["AVATAR_DIR"]
        # 创建avatar_dir
        avatar_dir.mkdir(parents=True,exist_ok=True)
        # 存放对应用户头像的文件夹
        if email_change:
            email=update_info["email"]
        else:
            email=origin_email
        if tools.decrypt_field(avatar["upload_token"]).split(",")[1]!=tem_path.name:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid or missing staged avatar")
        oneself_dir_name=tools.email_to_uuid(email=email)
        oneself_dir=avatar_dir/oneself_dir_name
        # 创建oneself_dir
        oneself_dir.mkdir(parents=True,exist_ok=True)
        avatar_path=oneself_dir/tem_path.name
        tem_path.replace(avatar_path)
        update_info["avatar"]="/"+avatar_path.relative_to(backend_dir).as_posix()
    stmt = update(
        Users
    ).where(
        Users.email == origin_email
    ).values(
        **update_info
    )
    result=await database.execute(
        statement=stmt
    )
    logger.debug(f"update row count is {result.rowcount}")
    # 数据没有任何更新
    if result.rowcount == 0:
        logger.debug(f"user date not update")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="date not update",
        )
    # 更新成功
    try:
        await database.commit()
        # 删除旧的文件目录或头像（头像修改了）
        if avatar is not None:
            origin_avatar = avatar["origin_avatar"]
            # 用户有原头像
            if origin_avatar is not None:
                old_avatar_dir = avatar_dir / tools.email_to_uuid(email=origin_email)
                # 邮箱只改大小写时 UUID 不变，新旧头像在同一个目录。
                if old_avatar_dir.resolve() != avatar_path.parent.resolve():
                    shutil.rmtree(path=old_avatar_dir, ignore_errors=False)
                else:
                    origin_avatar_path = backend_dir / origin_avatar.lstrip("/")
                    resolved_origin = origin_avatar_path.resolve()
                    # 同目录时只删除旧文件，不删除新头像或其他目录的文件。
                    if (resolved_origin.parent == avatar_path.parent.resolve()
                            and resolved_origin != avatar_path.resolve()):
                        try:
                            origin_avatar_path.unlink(missing_ok=True)
                            logger.debug("origin avatar deleted")
                        except PermissionError:
                            logger.error("No permission (file may be occupied or read-only)")
        return update_info
    except Exception as error:
        logger.debug(f"update user fail, {error}")
        await database.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="update user fail",
        )

# 批次返回用户发信息(大小写不敏感)
async def search_user_by_name(name:Optional[str],page:int,page_size:int,database:AsyncSession)->Sequence[Row[Any]]:
    # 全部查找
    if name is None:
        stmt=select(
            Users.username,
            Users.email,
            Users.phone,
            Users.status,
            Users.role,
        ).order_by(
            Users.id
        ).limit(
            limit=page_size
        ).offset(
            offset=(page-1)*page_size
        )
        result=await database.execute(statement=stmt)
    # 模糊查找
    else:
        stmt=select(
            Users.username,
            Users.email,
            Users.phone,
            Users.status,
            Users.role,
        ).where(
            Users.username.like(f"%{name}%")
        ).order_by(
            Users.id
        ).limit(
            limit=page_size
        ).offset(
            offset=(page-1)*page_size
        )
        result=await database.execute(statement=stmt)
    # 获取数据
    user=result.all()
    return user

# 添加用户
async def add_user(add_request:auth.RegisterRequest,database:AsyncSession):
    username=add_request.username
    email=add_request.email
    password=tools.hash_password(add_request.password)
    stmt=select(
        Users.username,
    ).where(
        Users.email==email
    )
    result=await database.execute(statement=stmt)
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="email already exists",
        )
    else:
        # 创建实例
        user=Users(
            username=username,
            email=email,
            password=password,
        )
        try:
            database.add(user)
            await database.commit()
            await database.refresh(user)
            return user
        except Exception as error:
            logger.debug(f"server abnormal, {error}")
            await database.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"server abnormal"
            )

# 删除用户
async def delete_user(emails:List[auth.Email],mode:str,database:AsyncSession,current_email:str):
    """
    Args:
        emails: 需要删除的用户实例
        mode: 删除的模式fast/ordinary（批量删除/逐个删除）
        database: 数据库实例
        current_email: 当前管理员的email
    """
    # 定位
    root=Path(__file__).parent.parent.resolve()
    avatar=root/os.environ["AVATAR_DIR"]
    # 快速批量删除
    if mode=="fast":
        emails=[email.email for email in emails]
        # 排除当前管理员
        if current_email in emails:
            emails.remove(current_email)
        stmt=delete(
            Users
        ).where(
            Users.email.in_(emails)
        )
        try:
            result=await database.execute(statement=stmt)
            await database.commit()
            # 如果删除成功，还要删除用户对应头像目录
            avatar_directory=map(lambda email:avatar/tools.email_to_uuid(email=email),emails)
            for directory in avatar_directory:
                tools.remove_directory(directory)
            # 返回删除的行数
            return result.rowcount
        except Exception as error:
            logger.debug(f"delete user fail, {error}")
            await database.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"delete user fail",
            )
    # 循环删除
    else:
        rowcount=0
        try:
            for email in emails:
                # 跳过删除当前管理员
                if email.email==current_email:
                    continue
                stmt=delete(
                    Users
                ).where(
                    Users.email==email.email
                )
                await database.execute(statement=stmt)
                rowcount+=1
            await database.commit()
            for email in emails:
                directory=avatar/tools.email_to_uuid(email=email.email)
                tools.remove_directory(directory)
            return rowcount
        except Exception as error:
            logger.debug(f"{email.email} delete fail, {error}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"delete user fail",
            )

# 获取除密码之外的所有数据
async def email_to_all_info(email:str,database:AsyncSession):
    stmt=select(
        Users.username,
        Users.email,
        Users.phone,
        Users.role,
        Users.avatar,
        Users.status
    ).where(
        Users.email==email
    )
    result=await database.execute(statement=stmt)
    user=result.first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{email} not exists",
        )
    return user

def admin_avatar_staging_dir(backend_dir: Path) -> Path:
    directory = backend_dir / os.environ["UPLOAD_DIR"]
    static_dir = backend_dir / "static"
    if directory.resolve() != directory or directory == static_dir or not directory.is_relative_to(static_dir):
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "invalid avatar upload directory")
    return directory


def _avatar_account_dir(backend_dir: Path, storage_dir: Path, email: str) -> Path:
    directory = backend_dir / storage_dir / tools.email_to_uuid(email=email)
    if directory.resolve() != directory or not directory.is_relative_to(backend_dir / "static"):
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "invalid avatar directory")
    return directory


# 修改用户接口
async def revise_user(data: Dict[str, Any], database: AsyncSession):
    fields = dict(data)
    email = fields.pop("email")
    avatar = fields.pop("avatar", None)
    old_avatar = None
    staged_path = None
    saved_path = None
    moved = False
    try:
        if fields.get("password") is not None:
            fields["password"] = tools.hash_password(fields["password"])

        if avatar is not None:
            # 锁定目标记录，旧头像以数据库中的地址为准。
            target = (await database.execute(
                select(Users.email, Users.avatar).where(Users.email == email).with_for_update()
            )).one_or_none()
            if target is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, "target user not found")
            old_avatar = target.avatar
            backend_dir = Path(__file__).resolve().parents[1]
            staging_dir = admin_avatar_staging_dir(backend_dir)
            try:
                token_email, final_name = tools.decrypt_field(avatar["upload_token"]).rsplit(",", 1)
            except (InvalidTag, ValueError) as exc:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid avatar upload token") from exc
            if token_email != target.email or not re.fullmatch(r"[0-9a-f]{32}\.(?!tmp$)[a-z0-9]+", final_name):
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid avatar upload token")

            # 只从暂存目录和 token 里的文件名定位图片。
            staged_path = staging_dir / final_name
            expected_path = "/" + staged_path.relative_to(backend_dir).as_posix()
            if (avatar["file_path"] != expected_path or staged_path.is_symlink()
                    or not staged_path.is_file()):
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid or missing staged avatar")

            avatar_dir = _avatar_account_dir(backend_dir, Path(os.environ["AVATAR_DIR"]), target.email)
            avatar_dir.mkdir(parents=True, exist_ok=True)
            saved_path = avatar_dir / final_name
            if saved_path.exists() or saved_path.is_symlink():
                raise HTTPException(status.HTTP_409_CONFLICT, "avatar file already exists")
            staged_path.replace(saved_path)
            moved = True
            fields["avatar"] = "/" + saved_path.relative_to(backend_dir).as_posix()

        if not fields:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "no user changes")
        stmt = update(Users).where(Users.email == email).values(**fields)
        result = await database.execute(statement=stmt)
        if result.rowcount != 1:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "target user not found")
        await database.commit()
    except Exception as error:
        try:
            await database.rollback()
        finally:
            if moved:
                try:
                    saved_path.replace(staged_path)
                except OSError as restore_error:
                    logger.warning("Could not restore staged avatar: {}", restore_error)
        if isinstance(error, HTTPException):
            raise
        logger.warning("Could not revise user: {}", type(error).__name__)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "revise user data fail") from error

    # 只清理该用户正式目录中的旧头像，清理失败不影响已提交的资料。
    if old_avatar and saved_path is not None:
        try:
            old_path = backend_dir / old_avatar.lstrip("/")
            if old_path.resolve() == old_path and old_path.parent == saved_path.parent and old_path != saved_path:
                old_path.unlink(missing_ok=True)
        except (OSError, RuntimeError, ValueError) as error:
            logger.warning("User updated, but old avatar cleanup failed: {}", error)

    response = {"email": email}
    if saved_path is not None:
        response["avatar"] = fields["avatar"]
    return response
