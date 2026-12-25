from . import base
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy import Integer,String,Time,Text,BigInteger,DateTime,ForeignKey
from datetime import time
from datetime import datetime

# 实验室表
class Labs(base.BaseModel):
    __tablename__ = "labs"
    id:Mapped[int]=mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )
    lab_name:Mapped[str]=mapped_column(
        String(50),
        nullable=False
    )
    location:Mapped[str]=mapped_column(
        String(50),
    )
    capacity:Mapped[int]=mapped_column(
        Integer,
        default=0,
    )
    open_time:Mapped[time]=mapped_column(
        Time,
        default=time(hour=9,minute=0,second=0)
    )
    close_time:Mapped[time]=mapped_column(
        Time,
        default=time(hour=21,minute=0,second=0)
    )
    description:Mapped[str]=mapped_column(
        Text,
        nullable=False
    )
    status:Mapped[str]=mapped_column(
        String(1),
        default="1",
        comment="是否被占用,0:未被占用,1:已被占用"
    )
    state:Mapped[str]=mapped_column(
        String(1),
        default="1",
        comment="是否关闭,0:未关闭,1:已关闭"
    )

# 实验室预约记录表
class Reservations(base.BaseModel):
    __tablename__ = "reservations"
    id:Mapped[int]=mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )
    user_id:Mapped[int]=mapped_column(
        BigInteger,
        ForeignKey(
            column="users.id",
            ondelete="CASCADE",
            onupdate="CASCADE"
        ),
        nullable=False
    )
    lab_id:Mapped[int]=mapped_column(
        BigInteger,
        ForeignKey(
            column="labs.id",
            ondelete="CASCADE",
            onupdate="CASCADE"
        ),
        nullable=False
    )
    start_at:Mapped[datetime]=mapped_column(
        DateTime,
        nullable=False,
        comment="预约开始时间"
    )
    end_at:Mapped[datetime]=mapped_column(
        DateTime,
        nullable=False,
        comment="预约结束时间"
    )
    status:Mapped[str]=mapped_column(
        String(20),
        nullable=False,
        default="approved",
    )
    purpose:Mapped[str]=mapped_column(
        String(500),
    )
    created_at:Mapped[datetime]=mapped_column(
        DateTime,
        nullable=False,
        default=datetime.now
    )
    updated_at:Mapped[datetime]=mapped_column(
        DateTime,
        nullable=False,
        default=datetime.now,
        onupdate=datetime.now
    )
