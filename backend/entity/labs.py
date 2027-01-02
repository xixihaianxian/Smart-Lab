from . import base
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy import Integer,String,Time,Text,BigInteger,DateTime,ForeignKey,Index,Date
from datetime import datetime,date,time
from typing import Optional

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
        String(100),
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
    poster:Mapped[Optional[str]]=mapped_column(
        String(255),
    )
    status:Mapped[str]=mapped_column(
        String(20),
        default="open",
        comment="实验室状态,open:开启,closed:暂时关闭,maintenance:维修中"
    )

# 实验室预约记录表
class Reservations(base.BaseModel,base.TimeModel):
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
            onupdate="CASCADE",
            name="fk_reservations_user",
        ),
        nullable=False
    )
    lab_id:Mapped[int]=mapped_column(
        BigInteger,
        ForeignKey(
            column="labs.id",
            ondelete="CASCADE",
            onupdate="CASCADE",
            name="fk_reservations_lab",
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
    __table_args__ = (
        Index("idx_user_start","user_id", "start_at"),
        Index("idx_start","start_at"),
        Index("idx_end","end_at"),
        Index("idx_lab_time","lab_id", "start_at", "end_at")
    )


class LaboratorySchedules(base.BaseModel,base.TimeModel):
    __tablename__ = "laboratory_schedules"
    id:Mapped[int]=mapped_column(
        BigInteger,
        autoincrement=True,
        primary_key=True
    )
    lab_id:Mapped[int]=mapped_column(
        BigInteger,
        ForeignKey(
            name="fk_schedule_lab",
            column="labs.id",
            ondelete="CASCADE",
        ),
        unique=True,
        nullable=False,
    )
    schedule_date:Mapped[date]=mapped_column(
        Date,
        unique=True,
        nullable=False,
    )
    status:Mapped[str]=mapped_column(
        String(20),
        default="open",
    )
    open_time:Mapped[time]=mapped_column(
        Time,
        default=time(hour=9,minute=0,second=0)
    )
    close_time:Mapped[time]=mapped_column(
        Time,
        default=time(hour=21,minute=0,second=0)
    )
    reason:Mapped[str]=mapped_column(
        Text,
    )
    __table_args__ = (
        Index("idx_schedule_date","schedule_date"),
    )