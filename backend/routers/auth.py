from fastapi import APIRouter,Depends,status
from fastapi import HTTPException
from schemas import auth
from utils import database_connection,tools
from sqlalchemy.ext.asyncio import AsyncSession
from crud import authenticate

router =APIRouter(
    prefix="/api/auth",
    tags=["Auth"]
)

# 登录接口
@router.post(path="/login")
async def login(response:auth.LoginRequest,database:AsyncSession=Depends(database_connection.get_db)):
    user=await authenticate.login_auth(response=response,database=database)
    # 验证失败
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Incorrect email or password")
    # 验证成功
    else:
        # 判断账号是否被禁用
        if user.status=="0":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="The user has been banned")
        login_response=auth.LoginResponse.model_validate(user)
        # token创建
        token=tools.create_access_token(user_id=user.id)
        return tools.serialization_response(
            status=status.HTTP_200_OK,
            message="success",
            token=token,
            data=login_response
        )

# 注册接口
@router.post(path="/register")
async def register(response:auth.RegisterRequest,database:AsyncSession=Depends(database_connection.get_db)):
    user=await authenticate.register_user(response=response,database=database)
    return tools.serialization_response(
        status=status.HTTP_200_OK,
        message="success",
        data=user
    )