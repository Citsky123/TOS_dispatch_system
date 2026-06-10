from datetime import datetime, time
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field


# ============================================================
# 人员
# ============================================================
class PersonnelCreate(BaseModel):
    name: str
    job_number: str
    email: Optional[str] = None
    status: int = 1
    ma_number: Optional[str] = None
    ma_password: Optional[str] = None
    department_number: Optional[str] = None
    department_id: Optional[str] = None
    job_id: Optional[str] = None
    leader_id: Optional[UUID] = None
    position: Optional[str] = None
    birthday: Optional[datetime] = None
    entry_date: Optional[datetime] = None
    start_date: Optional[datetime] = None
    quit_date: Optional[datetime] = None
    census_register: Optional[str] = None
    sex: Optional[int] = None
    degree: Optional[str] = None
    school: Optional[str] = None
    professional: Optional[str] = None
    address: Optional[str] = None
    nation: Optional[str] = None
    phone: Optional[str] = None
    cornet: Optional[str] = None
    photo_path: Optional[str] = None
    signature_path: Optional[str] = None


class PersonnelOut(BaseModel):
    id: UUID
    name: str
    job_number: str
    email: Optional[str]
    status: int
    ma_number: Optional[str]
    ma_password: Optional[str]
    department_number: Optional[str]
    department_id: Optional[str]
    job_id: Optional[str]
    leader_id: Optional[UUID]
    position: Optional[str]
    birthday: Optional[datetime]
    entry_date: Optional[datetime]
    start_date: Optional[datetime]
    quit_date: Optional[datetime]
    census_register: Optional[str]
    sex: Optional[int]
    degree: Optional[str]
    school: Optional[str]
    professional: Optional[str]
    address: Optional[str]
    nation: Optional[str]
    phone: Optional[str]
    cornet: Optional[str]
    photo_path: Optional[str]
    signature_path: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PersonnelUpdate(BaseModel):
    name: Optional[str] = None
    job_number: Optional[str] = None
    email: Optional[str] = None
    status: Optional[int] = None
    ma_number: Optional[str] = None
    ma_password: Optional[str] = None
    department_number: Optional[str] = None
    department_id: Optional[str] = None
    job_id: Optional[str] = None
    leader_id: Optional[UUID] = None
    position: Optional[str] = None
    birthday: Optional[datetime] = None
    entry_date: Optional[datetime] = None
    start_date: Optional[datetime] = None
    quit_date: Optional[datetime] = None
    census_register: Optional[str] = None
    sex: Optional[int] = None
    degree: Optional[str] = None
    school: Optional[str] = None
    professional: Optional[str] = None
    address: Optional[str] = None
    nation: Optional[str] = None
    phone: Optional[str] = None
    cornet: Optional[str] = None
    photo_path: Optional[str] = None
    signature_path: Optional[str] = None


class PersonnelStatusOut(BaseModel):
    id: UUID
    personnel_id: UUID
    status: str
    current_work_order_id: Optional[UUID]
    last_swipe_time: Optional[datetime]
    not_dispatchable_until: Optional[datetime]

    class Config:
        from_attributes = True


# ============================================================
# 工单
# ============================================================
class WorkOrderCreate(BaseModel):
    order_type: str
    source: str
    line_id: Optional[UUID] = None
    station_id: Optional[UUID] = None
    area_id: Optional[UUID] = None
    model_id: Optional[UUID] = None
    description: Optional[str] = None
    priority: int = 5
    created_by: Optional[UUID] = None
    alert_level: str = "normal"
    arrival_timeout_min: int = 10
    processing_timeout_min: int = 30


class WorkOrderOut(BaseModel):
    id: UUID
    order_no: str
    order_type: str
    alert_level: str
    source: str
    line_id: Optional[UUID]
    station_id: Optional[UUID]
    area_id: Optional[UUID]
    model_id: Optional[UUID]
    description: Optional[str]
    status: str
    priority: int
    created_by: Optional[UUID]
    assigned_to: Optional[UUID]
    arrived_at: Optional[datetime]
    arrival_timeout_min: int
    processing_timeout_min: int
    closed_at: Optional[datetime]
    close_reason: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# 派遣
# ============================================================
class ManualDispatchRequest(BaseModel):
    work_order_id: UUID
    target_personnel_id: UUID


class DispatchLogOut(BaseModel):
    id: UUID
    work_order_id: UUID
    personnel_id: UUID
    dispatch_type: str
    dispatch_round: int
    call_count: int
    call_failed: bool
    failure_reason: Optional[str]
    dispatched_at: datetime
    responded_at: Optional[datetime]
    result: Optional[str]

    class Config:
        from_attributes = True


# ============================================================
# 拒单
# ============================================================
class RejectionRequest(BaseModel):
    work_order_id: UUID
    personnel_id: Optional[UUID] = None
    reason: str
    noted_personnel: Optional[UUID] = None


class RejectionRecordOut(BaseModel):
    id: UUID
    work_order_id: UUID
    personnel_id: UUID
    rejected_by: UUID
    reject_type: str
    reject_reason: str
    rejected_at: datetime
    escalation_required: bool

    class Config:
        from_attributes = True


# ============================================================
# 支援
# ============================================================
class SupportRequest(BaseModel):
    work_order_id: UUID
    requester_id: UUID
    reason: str


class SupportRecordOut(BaseModel):
    id: UUID
    work_order_id: UUID
    requester_id: UUID
    support_personnel_id: Optional[UUID]
    support_reason: str
    status: str
    requested_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


# ============================================================
# 呼叫
# ============================================================
class CallRecordCreate(BaseModel):
    dispatch_log_id: UUID
    method: str
    result: str
    duration_sec: Optional[int] = None


class CallRecordOut(BaseModel):
    id: UUID
    dispatch_log_id: UUID
    call_method: str
    call_time: datetime
    call_result: str
    duration_sec: Optional[int]

    class Config:
        from_attributes = True


# ============================================================
# 排除池
# ============================================================
class ExclusionResult(BaseModel):
    eagle_replace: List[UUID]
    on_dispatch: List[UUID]
    not_dispatchable: List[UUID]
    meal_time: List[UUID]
    not_attended: List[UUID]


# ============================================================
# 机种主数据
# ============================================================
class ModelCreate(BaseModel):
    model_code: str
    model_name: str
    english_name: Optional[str] = None
    model_type: str = "MP"  # NPI / MP
    product_type: Optional[str] = None  # IPHONE / PAD / MAC / MSFT
    primary_alert_rules: Optional[dict] = None  # 关联一级预警规则（JSON，未来对接生产数据系统）


class ModelUpdate(BaseModel):
    model_code: Optional[str] = None
    model_name: Optional[str] = None
    english_name: Optional[str] = None
    model_type: Optional[str] = None
    product_type: Optional[str] = None
    primary_alert_rules: Optional[dict] = None


class ModelOut(BaseModel):
    id: UUID
    model_code: str
    model_name: str
    english_name: Optional[str]
    model_type: str
    product_type: Optional[str]
    primary_alert_rules: Optional[dict]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# 线体 / 区域 / 站别
# ============================================================
class LineCreate(BaseModel):
    line_code: str
    line_name: str
    model_id: Optional[UUID] = None
    line_type: str = "MP"  # NPI / MP
    line_category: Optional[str] = None  # low_speed / high_speed / manual / auto
    area_id: UUID
    standard_uph: Optional[int] = None
    actual_uph: Optional[int] = None
    run_status: str = "running"  # running / stopped / dismantled
    is_npi: bool = False


class LineUpdate(BaseModel):
    line_code: Optional[str] = None
    line_name: Optional[str] = None
    model_id: Optional[UUID] = None
    line_type: Optional[str] = None
    line_category: Optional[str] = None
    area_id: Optional[UUID] = None
    standard_uph: Optional[int] = None
    actual_uph: Optional[int] = None
    run_status: Optional[str] = None
    is_npi: Optional[bool] = None


class LineOut(BaseModel):
    id: UUID
    line_code: str
    line_name: str
    model_id: Optional[UUID]
    line_type: str
    line_category: Optional[str]
    area_id: UUID
    standard_uph: Optional[int]
    actual_uph: Optional[int]
    run_status: str
    is_npi: bool

    class Config:
        from_attributes = True


class AreaCreate(BaseModel):
    code: str
    name: str
    factory: Optional[str] = None  # 一厂/二厂/三厂/四厂
    area_type: str = "production"  # production / office / equipment / warehouse
    day_sdu_id: Optional[UUID] = None
    night_sdu_id: Optional[UUID] = None


class AreaUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    factory: Optional[str] = None
    area_type: Optional[str] = None
    day_sdu_id: Optional[UUID] = None
    night_sdu_id: Optional[UUID] = None


class AreaOut(BaseModel):
    id: UUID
    code: str
    name: str
    factory: Optional[str]
    area_type: str
    day_sdu_id: Optional[UUID]
    night_sdu_id: Optional[UUID]

    class Config:
        from_attributes = True


class AreaSDUCreate(BaseModel):
    personnel_id: UUID
    shift: str  # 'day' / 'night'


class AreaSDUOut(BaseModel):
    id: UUID
    area_id: UUID
    personnel_id: UUID
    shift: str

    class Config:
        from_attributes = True


class StationCreate(BaseModel):
    station_code: str
    station_name: str
    terminal_ip: Optional[str] = None


class StationUpdate(BaseModel):
    station_code: Optional[str] = None
    station_name: Optional[str] = None
    terminal_ip: Optional[str] = None


class StationOut(BaseModel):
    id: UUID
    station_code: str
    station_name: str
    terminal_ip: Optional[str]

    class Config:
        from_attributes = True


# ============================================================
# 机种-机种类型-站别通道
# ============================================================
class LineStationChannelCreate(BaseModel):
    model_id: UUID
    line_category: str = "auto"  # auto / low_speed / high_speed / manual
    station_id: UUID
    channel_count: int = 1


class LineStationChannelUpdate(BaseModel):
    channel_count: Optional[int] = None


class LineStationChannelOut(BaseModel):
    id: UUID
    model_id: UUID
    line_category: str
    station_id: UUID
    channel_count: int

    class Config:
        from_attributes = True


class LineStationChannelWithNamesOut(LineStationChannelOut):
    model_code: Optional[str] = None
    model_name: Optional[str] = None
    station_code: Optional[str] = None
    station_name: Optional[str] = None


# ============================================================
# 就餐时间
# ============================================================
class MealTimeCreate(BaseModel):
    personnel_id: UUID
    shift_type: str = "day"  # day / night
    day_lunch_start: Optional[time] = None
    day_lunch_end: Optional[time] = None
    day_dinner_start: Optional[time] = None
    day_dinner_end: Optional[time] = None
    night_lunch_start: Optional[time] = None
    night_lunch_end: Optional[time] = None
    night_dinner_start: Optional[time] = None
    night_dinner_end: Optional[time] = None
    is_exempt: bool = False


class MealTimeUpdate(BaseModel):
    shift_type: Optional[str] = None
    day_lunch_start: Optional[time] = None
    day_lunch_end: Optional[time] = None
    day_dinner_start: Optional[time] = None
    day_dinner_end: Optional[time] = None
    night_lunch_start: Optional[time] = None
    night_lunch_end: Optional[time] = None
    night_dinner_start: Optional[time] = None
    night_dinner_end: Optional[time] = None
    is_exempt: Optional[bool] = None


class MealTimeOut(BaseModel):
    id: UUID
    personnel_id: UUID
    shift_type: str
    day_lunch_start: Optional[time]
    day_lunch_end: Optional[time]
    day_dinner_start: Optional[time]
    day_dinner_end: Optional[time]
    night_lunch_start: Optional[time]
    night_lunch_end: Optional[time]
    night_dinner_start: Optional[time]
    night_dinner_end: Optional[time]
    is_exempt: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MealTimeWithPersonnelOut(MealTimeOut):
    personnel_name: Optional[str] = None
    job_number: Optional[str] = None


# ============================================================
# 系统配置
# ============================================================
class SystemConfigCreate(BaseModel):
    config_key: str
    config_value: str
    description: Optional[str] = None


class SystemConfigUpdate(BaseModel):
    config_value: Optional[str] = None
    description: Optional[str] = None


class SystemConfigOut(BaseModel):
    config_key: str
    config_value: str
    description: Optional[str]
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# 考勤刷卡
# ============================================================
class AttendanceSwipeCreate(BaseModel):
    personnel_id: UUID
    gate_code: Optional[str] = None
    direction: str = "in"  # in / out


class AttendanceSwipeOut(BaseModel):
    id: UUID
    personnel_id: UUID
    swipe_time: datetime
    gate_code: Optional[str]
    direction: str

    class Config:
        from_attributes = True


class AttendanceSwipeWithPersonnelOut(AttendanceSwipeOut):
    personnel_name: Optional[str] = None
    job_number: Optional[str] = None


# ============================================================
# 人员-区域/线体/机种关联 Out
# ============================================================
class PersonnelAreaOut(BaseModel):
    id: UUID
    personnel_id: UUID
    area_id: UUID
    is_primary: bool
    area_name: Optional[str] = None
    area_code: Optional[str] = None
    source: Optional[str] = None  # 'manual' / 'sdu'

    class Config:
        from_attributes = True


class PersonnelLineOut(BaseModel):
    id: UUID
    personnel_id: UUID
    line_id: UUID
    role_on_line: str
    line_name: Optional[str] = None
    line_code: Optional[str] = None
    source: Optional[str] = None  # 'manual' / 'model'

    class Config:
        from_attributes = True


class PersonnelModelOut(BaseModel):
    id: UUID
    personnel_id: UUID
    model_id: UUID
    role: str
    personnel_name: Optional[str] = None
    model_name: Optional[str] = None
    model_code: Optional[str] = None

    class Config:
        from_attributes = True


# ============================================================
# 兜底派遣日志
# ============================================================
class FallbackDispatchLogOut(BaseModel):
    id: UUID
    work_order_id: UUID
    original_excluded: List[UUID]
    released_personnel_id: UUID
    release_reason: str
    released_at: datetime
    restored_at: Optional[datetime]
    is_restored: bool

    class Config:
        from_attributes = True


# ============================================================
# 支援记录列表 Out
# ============================================================
class SupportRecordWithNamesOut(SupportRecordOut):
    requester_name: Optional[str] = None
    support_personnel_name: Optional[str] = None
    order_no: Optional[str] = None
