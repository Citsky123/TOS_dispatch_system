import uuid
from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Float,
    DateTime, Time, ForeignKey, ARRAY, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base


class Personnel(Base):
    __tablename__ = "personnel"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(64), nullable=False)
    job_number = Column(String(32), unique=True, nullable=False)
    email = Column(String(128))
    status = Column(Integer, nullable=False, default=1)  # 1-上班 2-请假 3-旷工 4-离岗
    ma_number = Column(String(32))
    ma_password = Column(String(128))
    department_number = Column(String(32))
    department_id = Column(String(32))  # HPTE / MAC / MS / 设备 / 软体
    job_id = Column(String(32))  # SDU / 产品工程师 / NPI
    leader_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"))
    position = Column(String(64))
    birthday = Column(DateTime(timezone=True))
    entry_date = Column(DateTime(timezone=True))
    start_date = Column(DateTime(timezone=True))
    quit_date = Column(DateTime(timezone=True))
    census_register = Column(String(256))
    sex = Column(Integer)  # 1-男 2-女
    degree = Column(String(32))
    school = Column(String(128))
    professional = Column(String(128))
    address = Column(String(256))
    nation = Column(String(32))
    phone = Column(String(20))
    cornet = Column(String(32))
    photo_path = Column(String(256))
    signature_path = Column(String(256))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    status_rel = relationship("PersonnelStatus", back_populates="personnel", uselist=False)
    areas = relationship("PersonnelArea", back_populates="personnel")
    lines = relationship("PersonnelLine", back_populates="personnel")
    model_links = relationship("PersonnelModel", back_populates="personnel")
    meal_time = relationship("MealTime", back_populates="personnel", uselist=False)


class Model(Base):
    """机种主数据表"""
    __tablename__ = "models"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_code = Column(String(32), unique=True, nullable=False)  # 机种编码（如 X3354）
    model_name = Column(String(64), nullable=False)  # 机种名称
    english_name = Column(String(64))  # 英文名称（如 Goodwell）
    model_type = Column(String(16), nullable=False, default="MP")  # NPI / MP（量产）
    product_type = Column(String(32))  # 机种产品：IPHONE / PAD / MAC / MSFT
    primary_alert_rules = Column(JSONB)  # 关联一级预警规则（JSON数组，未来对接生产数据系统，测试值超上下限触发一级预警后自动创建派遣工单，暂仅作配置占位）
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    lines = relationship("ProductionLine", back_populates="model")
    station_links = relationship("ModelStation", back_populates="model")
    personnel_links = relationship("PersonnelModel", back_populates="model")


class Area(Base):
    __tablename__ = "areas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(32), unique=True, nullable=False)
    name = Column(String(64), nullable=False)
    factory = Column(String(32))  # 所属厂区（一厂/二厂/三厂/四厂）
    area_type = Column(String(32), nullable=False, default="production")  # production / office / equipment / warehouse
    day_sdu_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"))  # SDU白班负责人
    night_sdu_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"))  # SDU夜班负责人
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    lines = relationship("ProductionLine", back_populates="area")
    day_sdu = relationship("Personnel", foreign_keys=[day_sdu_id])
    night_sdu = relationship("Personnel", foreign_keys=[night_sdu_id])
    sdus = relationship("AreaSDU", back_populates="area", cascade="all, delete-orphan")


class AreaSDU(Base):
    """区域-SDU负责人多对多中间表"""
    __tablename__ = "area_sdus"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    area_id = Column(UUID(as_uuid=True), ForeignKey("areas.id", ondelete="CASCADE"), nullable=False)
    personnel_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), nullable=False)
    shift = Column(String(8), nullable=False)  # 'day' / 'night'
    __table_args__ = (UniqueConstraint("area_id", "personnel_id", "shift"),)

    area = relationship("Area", back_populates="sdus")
    personnel = relationship("Personnel")


class ProductionLine(Base):
    __tablename__ = "production_lines"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    line_code = Column(String(32), unique=True, nullable=False)
    line_name = Column(String(64), nullable=False)
    model_id = Column(UUID(as_uuid=True), ForeignKey("models.id"))  # 所属机种
    line_type = Column(String(16), nullable=False, default="MP")  # 线体类型：NPI / MP
    line_category = Column(String(32))  # 机种类型：low_speed / high_speed / manual / auto
    area_id = Column(UUID(as_uuid=True), ForeignKey("areas.id"), nullable=False)
    standard_uph = Column(Integer)  # 标准UPH
    actual_uph = Column(Integer)  # 实际UPH（关联当日生产数据，暂由人工录入或留空）
    run_status = Column(String(16), nullable=False, default="running")  # running / stopped / dismantled
    is_npi = Column(Boolean, nullable=False, default=False)  # 冗余：是否NPI线
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    model = relationship("Model", back_populates="lines")
    area = relationship("Area", back_populates="lines")
    station_links = relationship("LineStation", back_populates="line", cascade="all, delete-orphan")
    personnel_links = relationship("PersonnelLine", back_populates="line", cascade="all, delete-orphan")


class Station(Base):
    """站别主数据表（独立于线体）"""
    __tablename__ = "stations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    station_code = Column(String(32), unique=True, nullable=False)
    station_name = Column(String(64), nullable=False)  # IR / FDR / WUP / FT
    terminal_ip = Column(String(64))  # 对应呼叫终端IP
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    model_links = relationship("ModelStation", back_populates="station")
    line_links = relationship("LineStation", back_populates="station")


class ModelStation(Base):
    """机种-站别关联表"""
    __tablename__ = "model_stations"
    __table_args__ = (UniqueConstraint("model_id", "station_id"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_id = Column(UUID(as_uuid=True), ForeignKey("models.id"), nullable=False)
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.id"), nullable=False)

    model = relationship("Model", back_populates="station_links")
    station = relationship("Station", back_populates="model_links")


class LineStation(Base):
    """线体-站别关联表"""
    __tablename__ = "line_stations"
    __table_args__ = (UniqueConstraint("line_id", "station_id"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    line_id = Column(UUID(as_uuid=True), ForeignKey("production_lines.id"), nullable=False)
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.id"), nullable=False)

    line = relationship("ProductionLine", back_populates="station_links")
    station = relationship("Station", back_populates="line_links")


class LineStationChannel(Base):
    """机种-机种类型-站别通道表（同一机种下不同机种类型、不同站别可有不同通道数）"""
    __tablename__ = "line_station_channels"
    __table_args__ = (UniqueConstraint("model_id", "line_category", "station_id"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_id = Column(UUID(as_uuid=True), ForeignKey("models.id"), nullable=False)
    line_category = Column(String(32), nullable=False, default="auto")  # auto / low_speed / high_speed / manual
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.id"), nullable=False)
    channel_count = Column(Integer, nullable=False, default=1)  # 该通道数量

    model = relationship("Model")
    station = relationship("Station")


class PersonnelArea(Base):
    __tablename__ = "personnel_areas"
    __table_args__ = (UniqueConstraint("personnel_id", "area_id"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    personnel_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), nullable=False)
    area_id = Column(UUID(as_uuid=True), ForeignKey("areas.id"), nullable=False)
    is_primary = Column(Boolean, nullable=False, default=True)

    personnel = relationship("Personnel", back_populates="areas")
    area = relationship("Area")


class PersonnelLine(Base):
    __tablename__ = "personnel_lines"
    __table_args__ = (UniqueConstraint("personnel_id", "line_id", "role_on_line"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    personnel_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), nullable=False)
    line_id = Column(UUID(as_uuid=True), ForeignKey("production_lines.id"), nullable=False)
    role_on_line = Column(String(32), nullable=False, default="owner")  # owner / backup / npi_owner

    personnel = relationship("Personnel", back_populates="lines")
    line = relationship("ProductionLine", back_populates="personnel_links")


class PersonnelModel(Base):
    """人员-机种关联（机种负责人）"""
    __tablename__ = "personnel_models"
    __table_args__ = (UniqueConstraint("personnel_id", "model_id", "role"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    personnel_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), nullable=False)
    model_id = Column(UUID(as_uuid=True), ForeignKey("models.id"), nullable=False)
    role = Column(String(32), nullable=False, default="owner")  # owner / backup

    personnel = relationship("Personnel", back_populates="model_links")
    model = relationship("Model", back_populates="personnel_links")


class PersonnelStatus(Base):
    __tablename__ = "personnel_status"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    personnel_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), unique=True, nullable=False)
    status = Column(String(32), nullable=False, default="idle")
    current_work_order_id = Column(UUID(as_uuid=True), ForeignKey("work_orders.id"))
    last_swipe_time = Column(DateTime(timezone=True))
    not_dispatchable_until = Column(DateTime(timezone=True))
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    personnel = relationship("Personnel", back_populates="status_rel")
    current_work_order = relationship("WorkOrder", foreign_keys=[current_work_order_id])


class WorkOrder(Base):
    __tablename__ = "work_orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_no = Column(String(64), unique=True, nullable=False)
    order_type = Column(String(32), nullable=False)
    alert_level = Column(String(16), nullable=False, default="normal")
    source = Column(String(32), nullable=False)
    line_id = Column(UUID(as_uuid=True), ForeignKey("production_lines.id"))
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.id"))
    area_id = Column(UUID(as_uuid=True), ForeignKey("areas.id"))
    model_id = Column(UUID(as_uuid=True), ForeignKey("models.id"))  # 关联机种
    description = Column(Text)
    status = Column(String(32), nullable=False, default="pending")
    priority = Column(Integer, nullable=False, default=5)
    created_by = Column(UUID(as_uuid=True), ForeignKey("personnel.id"))
    assigned_to = Column(UUID(as_uuid=True), ForeignKey("personnel.id"))
    arrived_at = Column(DateTime(timezone=True))
    arrival_timeout_min = Column(Integer, nullable=False, default=10)
    processing_timeout_min = Column(Integer, nullable=False, default=30)
    closed_at = Column(DateTime(timezone=True))
    close_reason = Column(Text)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    line = relationship("ProductionLine")
    station = relationship("Station")
    area = relationship("Area")
    creator = relationship("Personnel", foreign_keys=[created_by])
    assignee = relationship("Personnel", foreign_keys=[assigned_to])
    dispatch_logs = relationship("DispatchLog", back_populates="work_order")


class DispatchLog(Base):
    __tablename__ = "dispatch_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    work_order_id = Column(UUID(as_uuid=True), ForeignKey("work_orders.id"), nullable=False)
    personnel_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), nullable=False)
    dispatch_type = Column(String(32), nullable=False)  # auto / manual / fallback / support
    dispatch_round = Column(Integer, nullable=False, default=1)
    call_count = Column(Integer, nullable=False, default=0)
    call_failed = Column(Boolean, nullable=False, default=False)
    failure_reason = Column(Text)
    dispatched_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    responded_at = Column(DateTime(timezone=True))
    result = Column(String(32))  # accepted / rejected / failed / timeout

    work_order = relationship("WorkOrder", back_populates="dispatch_logs")
    personnel = relationship("Personnel")
    call_records = relationship("CallRecord", back_populates="dispatch_log")


class FallbackDispatchLog(Base):
    __tablename__ = "fallback_dispatch_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    work_order_id = Column(UUID(as_uuid=True), ForeignKey("work_orders.id"), nullable=False)
    original_excluded = Column(ARRAY(UUID(as_uuid=True)), nullable=False)
    released_personnel_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), nullable=False)
    release_reason = Column(String(64), nullable=False)
    released_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    restored_at = Column(DateTime(timezone=True))
    is_restored = Column(Boolean, nullable=False, default=False)

    work_order = relationship("WorkOrder")
    released_personnel = relationship("Personnel")


class RejectionRecord(Base):
    __tablename__ = "rejection_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    work_order_id = Column(UUID(as_uuid=True), ForeignKey("work_orders.id"), nullable=False)
    personnel_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), nullable=False)
    rejected_by = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), nullable=False)
    reject_type = Column(String(32), nullable=False)  # personnel_apply / eagle_active
    reject_reason = Column(Text, nullable=False)
    rejected_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    escalation_required = Column(Boolean, nullable=False, default=False)

    work_order = relationship("WorkOrder")
    personnel = relationship("Personnel", foreign_keys=[personnel_id])
    rejector = relationship("Personnel", foreign_keys=[rejected_by])


class SupportRecord(Base):
    __tablename__ = "support_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    work_order_id = Column(UUID(as_uuid=True), ForeignKey("work_orders.id"), nullable=False)
    requester_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), nullable=False)
    support_personnel_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"))
    support_reason = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="pending")
    requested_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at = Column(DateTime(timezone=True))

    work_order = relationship("WorkOrder")
    requester = relationship("Personnel", foreign_keys=[requester_id])
    support_personnel = relationship("Personnel", foreign_keys=[support_personnel_id])


class AttendanceSwipe(Base):
    __tablename__ = "attendance_swipes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    personnel_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), nullable=False)
    swipe_time = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    gate_code = Column(String(32))
    direction = Column(String(8), nullable=False, default="in")

    personnel = relationship("Personnel")


class CallRecord(Base):
    __tablename__ = "call_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dispatch_log_id = Column(UUID(as_uuid=True), ForeignKey("dispatch_logs.id"), nullable=False)
    call_method = Column(String(16), nullable=False)  # radio / phone
    call_time = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    call_result = Column(String(16), nullable=False)  # success / no_answer / failed
    duration_sec = Column(Integer)

    dispatch_log = relationship("DispatchLog", back_populates="call_records")


class MealTime(Base):
    __tablename__ = "meal_times"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    personnel_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id"), unique=True, nullable=False)
    shift_type = Column(String(16), nullable=False, default="day")  # day / night
    day_lunch_start = Column(Time)
    day_lunch_end = Column(Time)
    day_dinner_start = Column(Time)
    day_dinner_end = Column(Time)
    night_lunch_start = Column(Time)
    night_lunch_end = Column(Time)
    night_dinner_start = Column(Time)
    night_dinner_end = Column(Time)
    is_exempt = Column(Boolean, nullable=False, default=False)  # 是否免就餐
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    personnel = relationship("Personnel", back_populates="meal_time")


class SystemConfig(Base):
    __tablename__ = "system_config"

    config_key = Column(String(64), primary_key=True)
    config_value = Column(Text, nullable=False)
    description = Column(Text)
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
