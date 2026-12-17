from fastapi.security import OAuth2PasswordBearer
from fastapi import Depends,HTTPException,status
from sqlalchemy.ext.asyncio import AsyncSession
from . import database_connection
from . import tools,load_logger
import jwt
from crud import authenticate
from sqlalchemy.engine import Row
from typing import Any

oauth2_schema=OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# 日志工具
logger=load_logger.logger_bar()

# 判断token是否合法
async def token2user(token=Depends(oauth2_schema),db:AsyncSession=Depends(database_connection.get_db))->Row[Any]:
    """
    判断token是否合法

    Args:
        token: 前端返回回来的token
        db: 数据库
    Returns:
        用户实例
    """
    try:
        token=tools.decode_access_token(token)
    # token失效
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Login session expired; please log in again."
        )
    # 获取用户user_id
    user_id=token.get("user_id")
    # 无效登录凭证
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )
    # 判断用户是否存在
    user=await authenticate.user_by_id(user_id=user_id,database=db)
    # 查无此人
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    # 验证户用status
    if user.status=="0":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User disabled",
        )
    # 所用判断通过
    return user

# 身份验证(admin/student)
async def identity_validation(user:Row[Any]=Depends(token2user))->Row[Any]:
    role=user.role
    if role=="admin":
        return user
    else:
        logger.debug(f"user role is {role}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="user role not accepted"
        )