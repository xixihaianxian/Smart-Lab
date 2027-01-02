import yaml
import jwt
import os
from . import load_logger
import bcrypt
from typing import Union,Dict,Any,Optional
from pydantic import BaseModel
from datetime import date,datetime,timedelta,timezone,time
from dotenv import load_dotenv
import uuid
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import shutil
from pathlib import Path
from cryptography.fernet import Fernet

load_dotenv()

# 获取配置
expire_hours=int(os.environ["JWT_EXPIRE_HOURS"])
jwt_secret_key=os.environ["JWT_SECRET_KEY"]
jwt_algorithm=os.environ["JWT_ALGORITHM"]

# 获取日志
logger=load_logger.logger_bar()

LAB_TIMEZONE = timezone(timedelta(hours=8), "Asia/Shanghai")

# 登录yaml配置文件
def load_yaml(path:Union[str,os.PathLike[str]]):
    """
    Params:
        path: yaml文件的路径
    Returns:
        配置
    """
    try:
        with open(path,"r",encoding="utf-8") as f:
            file=yaml.safe_load(
                stream=f
            )
        logger.info(f"{path} read success!")
        return file
    except FileNotFoundError:
        logger.error(f"{path} not found!")
        raise FileNotFoundError(f"{path} not found!") from None

# 结构化response
def serialization_response(status:int,message:str,data:Union[Dict,BaseModel],token:Optional[str]=None):
    if hasattr(data,"model_dump"):
        data=data.model_dump(by_alias=True)
    # 判断是否配置token
    if token is None:
        return {
            "status":status,
            "message":message,
            "data":data
        }
    else:
        return {
            "status":status,
            "message":message,
            "token":token,
            "data":data
        }

# 创建jwt token
def create_access_token(user_id:int)->str:
    """
    创建JWT token
    Args:
        user_id: 用户id
    Returns:
        jwt token
    """
    logger.debug(f"create access token {user_id}")
    expire=datetime.now(tz=LAB_TIMEZONE)+timedelta(hours=expire_hours)
    # 将过期时间转化为时间戳
    expire=expire.timestamp()
    payload={
        "user_id":user_id,
        "exp":expire
    }
    jwt_token=jwt.encode(
        payload=payload,
        key=jwt_secret_key,
        algorithm=jwt_algorithm
    )
    return jwt_token

# 解析jwt token
def decode_access_token(token:str)->dict:
    """
    解析jwt token
    Args:
        token: jwt token
    """
    result=jwt.decode(
        jwt=token,
        key=jwt_secret_key,
        algorithms=[jwt_algorithm]
    )
    return result

# 密码加密
def hash_password(password:str):
    """
    密码加密
    Args:
        password: 密码
    """
    result=bcrypt.hashpw(
        password=password.encode("utf-8"),
        salt=bcrypt.gensalt()
    )
    result=result.decode("utf-8")
    return result

# 密码验证
def verify_password(password:str,hashed_password:str)->bool:
    result=bcrypt.checkpw(
        password=password.encode("utf-8"),
        hashed_password=hashed_password.encode("utf-8")
    )
    return result

# 使用email生成唯一标识符
def email_to_uuid(email:str)->str:
    normalized=email.strip().lower()
    return str(uuid.uuid5(uuid.NAMESPACE_URL,f"mailto:{normalized}"))

# 加密字段
def encrypt_field(field:str)->str:
    key=os.environ["EMAIL_KEY"].encode("utf-8")
    aes = AESGCM(key=key)
    # 每次加密使用随机 nonce
    nonce = os.urandom(12)
    encrypted = aes.encrypt(
        nonce,
        field.encode("utf-8"),
        None
    )
    return base64.urlsafe_b64encode(
        nonce + encrypted
    ).decode("utf-8")

# 解密邮箱
def decrypt_field(encrypted_field:str)->str:
    key=os.environ["EMAIL_KEY"].encode("utf-8")
    aes = AESGCM(key=key)
    data = base64.urlsafe_b64decode(encrypted_field)
    nonce = data[:12]
    ciphertext = data[12:]
    return aes.decrypt(nonce, ciphertext, None).decode("utf-8")

# 删除目录
def remove_directory(directory:Union[str,os.PathLike[str]]):
    if isinstance(directory,str):
        directory=Path(directory)
    else:
        directory=Path(os.fspath(directory))
    if directory.exists():
        try:
            shutil.rmtree(directory,ignore_errors=False)
            logger.info(f"{directory} removed")
        except PermissionError as error:
            logger.error(f"{directory} no permission, {error}")
        except Exception as error:
            logger.error(f"remove {directory} fail, {error}")

def status_judgment(
    start_time: Optional[time],
    close_time: Optional[time],
    notice_status: Optional[str],
    default_status: str,
    *,
    schedule_date: Optional[date] = None,
    now: Optional[datetime] = None,
) -> str:
    """按北京时间判断状态，开放区间包含起止时刻。

    schedule_date 仅用于区分有无排班，不参与日期比较。
    无时区的 now 视为北京时间。
    """
    scheduled_status = (notice_status or "").strip() or "closed"
    before_open_status = scheduled_status if schedule_date is not None else "closed"
    if start_time is None or close_time is None:
        return before_open_status
    # 获取当前时间日期
    if now is None:
        now = datetime.now(LAB_TIMEZONE)
    elif now.utcoffset() is not None:
        now = now.astimezone(LAB_TIMEZONE)
    # 更新状态
    current_time = now.time()
    if current_time < start_time:
        return before_open_status
    if current_time > close_time:
        return "closed"
    return default_status

# 加密地址
def encryption_location(location:str):
    key=os.environ["LOCATION_KEY"].encode("utf-8")
    cipher = Fernet(key)
    encrypted = cipher.encrypt(location.encode("utf-8")).decode("utf-8")
    return encrypted

# 解密地址
def decoding_location(encrypted:str):
    key=os.environ["LOCATION_KEY"].encode("utf-8")
    cipher = Fernet(key)
    decrypted = cipher.decrypt(encrypted).decode("utf-8")
    return decrypted

# 判断目录是否没空
def is_dir_empty(path: str) -> bool:
    with os.scandir(path) as it:
        return next(it, None) is None