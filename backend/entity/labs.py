from . import base
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy import Integer,String,Time,Text
from datetime import time

class Labs(base.BaseModel):
    __tablename__ = "labs"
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