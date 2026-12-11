from sqlalchemy import update,select,text,and_
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import AsyncSession
from schemas import auth
from entity.user import Users
from typing import Union,Any
from utils import tools
from fastapi import HTTPException,status
from typing import Dict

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