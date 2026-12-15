from sqlalchemy.ext.asyncio import AsyncSession
from entity.user import Users
from sqlalchemy import select,and_,update
from utils import load_logger
from fastapi import HTTPException,status

logger=load_logger.logger_bar()

async def email_to_avatar(email:str,database:AsyncSession):
    """
    返回avatar字段
    """
    stmt=select(
        Users.avatar
    ).where(
        Users.email==email
    )
    result=await database.execute(statement=stmt)
    avatar=result.scalar_one()
    return avatar

# 根据email获取密码
async def email_to_password(email:str,database:AsyncSession):
    """
    根据email获取password
    """
    stmt=select(
        Users.password
    ).where(
        Users.email==email
    )
    result=await database.execute(statement=stmt)
    password=result.scalar_one()
    return password

# 更新密码
async def update_password(email:str,password:str,database:AsyncSession):
    stmt=update(
        Users
    ).where(
        Users.email==email
    ).values(
        password=password
    )
    try:
        result=await database.execute(statement=stmt)
        await database.commit()
        if result.rowcount==0:
            logger.debug(f"update password invalid, update row count is {result.rowcount}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"update password invalid"
            )
    except Exception as error:
        logger.error(f"password update error,{error}")
        await database.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"update password error"
        )