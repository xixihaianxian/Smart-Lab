from fastapi import APIRouter,Depends,status,File,UploadFile
from fastapi import HTTPException
from schemas import auth,upload
from utils import database_connection,tools,token_validation
from sqlalchemy.ext.asyncio import AsyncSession
from crud import authenticate
from sqlalchemy.engine import Row
from typing import Any,Optional,Dict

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

# 获取用户基本信息
@router.get(path="/user")
async def fetch_user_info(user:Row[Any]=Depends(token_validation.token2user),database:AsyncSession=Depends(database_connection.get_db)):
    """
    Args:
        user:用户基本信息
        database:数据库对象
    """
    user_info=await authenticate.email_by_user(user=user,database=database)
    # 一般不会出现这种情况，因为之前已经验证过了，这里写出来只是为了逻辑通畅
    if user_info is None:
        raise HTTPException(
            status_code=status.HTTPP_500_INTERNAL_SERVER_ERROR,
            detail="Server error",
        )
    else:
        user=auth.LoginResponse.model_validate(user_info)
        return tools.serialization_response(
            status=status.HTTP_200_OK,
            message="success",
            data=user
        )

# 更新用户基本信息
@router.put(path="/update/user/info")
async def update_user_info(
        update: auth.UserUpdateRequest,
        avatar: Optional[upload.FileResponse]=None,
        database: AsyncSession = Depends(database_connection.get_db),
        user: Row[Any] = Depends(token_validation.token2user)
):
    """
    Args:
        update:需要跟新的信息
        avatar:头像数据
        database:数据库
        user:当前用户基本信息
    """
    result=await authenticate.update_user(
        user=user,
        update_info=update,
        avatar=avatar if avatar is None else avatar.model_dump(),
        database=database
    )
    response=auth.UserUpdateResponse.model_validate(result)
    return tools.serialization_response(
        status=status.HTTP_200_OK,
        message="success",
        data=response
    )

# 用户管理界面接口
@router.get(path="/user/manage")
async def mange_user(page:int,
                     page_size:int,
                     name:Optional[str]=None,
                     user:Row[Any]=Depends(token_validation.identity_validation),
                     database:AsyncSession=Depends(database_connection.get_db)
):
    """
    Args:
        name: 要查询的用户的名字,默认是none，查询所有的人的数据
        page: page
        page_size: size
        user: 当前用户的信息
        database: 数据库
    """
    user_data=await authenticate.search_user_by_name(name, page, page_size, database)
    users=[auth.UserInfo.model_validate(user) for user in user_data]
    total=len(user_data)
    return tools.serialization_response(
        status=status.HTTP_200_OK,
        message="success",
        data=auth.PageResponse(users=users,total=total)
    )

# 管理员创建用户api
@router.post(path="/user/add")
async def create_user(
        request:auth.RegisterRequest,
        user:Row[Any]=Depends(token_validation.identity_validation),
        database:AsyncSession=Depends(database_connection.get_db)):
    result=await authenticate.add_user(add_request=request,database=database)
    return tools.serialization_response(
        status=status.HTTP_201_CREATED,
        message="success",
        data={
            "username":result.username,
            "email":result.email,
        }
    )

# 管理员删除用户api
@router.post(path="/user/delete")
async def delete_user(
        emails:auth.DeleteUserResponse,
        user:Row[Any]=Depends(token_validation.identity_validation),
        database:AsyncSession=Depends(database_connection.get_db)):
    current_admin_email=user.email
    total=emails.total
    if total==0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="no data"
        )
    else:
        mode=emails.mode
        result=await authenticate.delete_user(emails=emails.emails,database=database,mode=mode,current_email=current_admin_email)
        return tools.serialization_response(
            status=status.HTTP_200_OK,
            message="success",
            data={
                "rowcount":result
            }
        )

# 获取用户所有的数据
@router.get(path="/fetch/all/data")
async def get_user_all_data(
        email:str,
        user:Row[Any]=Depends(token_validation.identity_validation),
        database:AsyncSession=Depends(database_connection.get_db),
):
    user=await authenticate.email_to_all_info(email,database)
    response=auth.AllUserResponse.model_validate(user)
    return tools.serialization_response(
        status=status.HTTP_200_OK,
        message="success",
        data=response
    )

# 更新用户数据
@router.put(path="/user/revise")
async def update_use(
        request:auth.ReviseUserResponse,
        user:Row[Any]=Depends(token_validation.identity_validation),
        database:AsyncSession=Depends(database_connection.get_db)
):
    data = request.model_dump(exclude={"avatar"}, exclude_none=True, exclude_unset=True)
    if request.avatar is not None:
        data["avatar"] = request.avatar.model_dump()
    result = await authenticate.revise_user(data=data, database=database)
    return tools.serialization_response(
        status=status.HTTP_200_OK,
        message="success",
        data=result
    )