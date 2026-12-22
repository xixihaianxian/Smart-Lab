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
    origin_email=user.email
    update_info=update_info.model_dump(
        exclude_none=True,
        exclude_unset=True
    )
    # 判断avatar是否更新
    if avatar is None:
        pass
    else:
        file_name=avatar["data"]["file_path"]
        update_info["avatar"]=file_name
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
    try:
        await database.commit()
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

# 修改用户接口
async def revise_user(data:Dict[str,Any],database:AsyncSession):
    email=data["email"]
    # 修改数据输入格式
    if data.get("avatar") is not None:
        avatar=data["avatar"]["file_path"]
        data["avatar"] = avatar
    if data.get("password") is not None:
        password=tools.hash_password(data["password"])
        data["password"] = password
    stmt=update(
        Users
    ).values(
        **data
    ).where(
        Users.email==email
    )
    try:
        result=await database.execute(statement=stmt)
        await database.commit()
        logger.debug(f"revise user data count is {result.rowcount}")
        if result.rowcount==1:
            return {
                "email":email,
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"revise user data fail",
            )
    except Exception as error:
        await database.rollback()
        logger.debug(f"revise user data fail, {error}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"revise user data fail",
        )