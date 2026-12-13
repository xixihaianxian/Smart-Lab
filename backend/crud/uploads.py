from sqlalchemy.ext.asyncio import AsyncSession
from entity.user import Users
from sqlalchemy import select,and_
from utils import load_logger

logger=load_logger.logger_bar()

async def email_by_avatar(email:str,database:AsyncSession):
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