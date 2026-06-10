import uuid
from datetime import datetime
from typing import List
from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import cast, Integer, case

from models import get_db, Base, engine
from models.tables import (
    Personnel, PersonnelStatus, Area, AreaSDU, ProductionLine, Station,
    Model, ModelStation, LineStationChannel, PersonnelModel,
    PersonnelArea, PersonnelLine, WorkOrder, MealTime,
    SystemConfig, AttendanceSwipe, FallbackDispatchLog, SupportRecord,
)
from core import (
    ExclusionEngine, DispatchEngine, FallbackEngine,
    RejectionEngine, SupportEngine, FailureHandler,
)
from .schemas import (
    PersonnelCreate, PersonnelUpdate, PersonnelOut, PersonnelStatusOut,
    WorkOrderCreate, WorkOrderOut,
    ManualDispatchRequest, DispatchLogOut,
    RejectionRequest, RejectionRecordOut,
    SupportRequest, SupportRecordOut,
    CallRecordCreate, CallRecordOut,
    ExclusionResult,
    ModelCreate, ModelUpdate, ModelOut,
    LineCreate, LineUpdate, LineOut,
    AreaCreate, AreaUpdate, AreaOut,
    AreaSDUCreate, AreaSDUOut,
    StationCreate, StationUpdate, StationOut,
    LineStationChannelCreate, LineStationChannelUpdate, LineStationChannelOut, LineStationChannelWithNamesOut,
    MealTimeCreate, MealTimeUpdate, MealTimeOut, MealTimeWithPersonnelOut,
    SystemConfigCreate, SystemConfigUpdate, SystemConfigOut,
    AttendanceSwipeCreate, AttendanceSwipeOut, AttendanceSwipeWithPersonnelOut,
    PersonnelAreaOut, PersonnelLineOut, PersonnelModelOut,
    FallbackDispatchLogOut,
    SupportRecordWithNamesOut,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="派遣系统", version="1.0.0")

# 挂载静态文件
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/static/dispatch.html")


# ============================================================
# 人员管理
# ============================================================
@app.post("/personnel", response_model=PersonnelOut, tags=["人员"])
def create_personnel(data: PersonnelCreate, db: Session = Depends(get_db)):
    p = Personnel(**data.model_dump())
    db.add(p)
    db.flush()
    # 创建对应的状态记录
    status = PersonnelStatus(personnel_id=p.id, status="idle")
    db.add(status)
    db.commit()
    db.refresh(p)
    return p


@app.get("/personnel", response_model=List[PersonnelOut], tags=["人员"])
def list_personnel(
    status: int = None,
    department_id: str = None,
    job_id: str = None,
    db: Session = Depends(get_db),
):
    q = db.query(Personnel)
    if status is not None:
        q = q.filter(Personnel.status == status)
    if department_id:
        q = q.filter(Personnel.department_id == department_id)
    if job_id:
        q = q.filter(Personnel.job_id == job_id)
    return q.order_by(cast(Personnel.ma_number, Integer).nullslast()).all()


@app.get("/personnel/{personnel_id}", response_model=PersonnelOut, tags=["人员"])
def get_personnel(personnel_id: uuid.UUID, db: Session = Depends(get_db)):
    p = db.query(Personnel).filter_by(id=personnel_id).first()
    if not p:
        raise HTTPException(404, "人员不存在")
    return p


@app.put("/personnel/{personnel_id}", response_model=PersonnelOut, tags=["人员"])
def update_personnel(personnel_id: uuid.UUID, data: PersonnelUpdate, db: Session = Depends(get_db)):
    p = db.query(Personnel).filter_by(id=personnel_id).first()
    if not p:
        raise HTTPException(404, "人员不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(p, key, value)
    db.commit()
    db.refresh(p)
    return p


@app.delete("/personnel/{personnel_id}", tags=["人员"])
def delete_personnel(personnel_id: uuid.UUID, db: Session = Depends(get_db)):
    p = db.query(Personnel).filter_by(id=personnel_id).first()
    if not p:
        raise HTTPException(404, "人员不存在")

    # 先删除所有引用该人员的外键关联记录
    from models.tables import (
        PersonnelStatus, PersonnelArea, PersonnelLine, PersonnelModel,
        MealTime, AttendanceSwipe, WorkOrder, DispatchLog,
        FallbackDispatchLog, RejectionRecord, SupportRecord,
    )

    # 人员状态、关联、就餐时间、考勤记录
    db.query(PersonnelStatus).filter_by(personnel_id=personnel_id).delete()
    db.query(PersonnelArea).filter_by(personnel_id=personnel_id).delete()
    db.query(PersonnelLine).filter_by(personnel_id=personnel_id).delete()
    db.query(PersonnelModel).filter_by(personnel_id=personnel_id).delete()
    db.query(MealTime).filter_by(personnel_id=personnel_id).delete()
    db.query(AttendanceSwipe).filter_by(personnel_id=personnel_id).delete()

    # 工单：将 created_by / assigned_to 置空
    db.query(WorkOrder).filter_by(created_by=personnel_id).update({"created_by": None})
    db.query(WorkOrder).filter_by(assigned_to=personnel_id).update({"assigned_to": None})

    # 派遣日志
    db.query(DispatchLog).filter_by(personnel_id=personnel_id).delete()

    # 兜底派遣日志
    db.query(FallbackDispatchLog).filter_by(released_personnel_id=personnel_id).delete()

    # 拒单记录
    db.query(RejectionRecord).filter_by(personnel_id=personnel_id).delete()
    db.query(RejectionRecord).filter_by(rejected_by=personnel_id).delete()

    # 支援记录
    db.query(SupportRecord).filter_by(requester_id=personnel_id).delete()
    db.query(SupportRecord).filter_by(support_personnel_id=personnel_id).update({"support_personnel_id": None})

    # 区域表 SDU 负责人引用置空
    db.query(Area).filter_by(day_sdu_id=personnel_id).update({"day_sdu_id": None})
    db.query(Area).filter_by(night_sdu_id=personnel_id).update({"night_sdu_id": None})
    # 区域多SDU关联清除
    db.query(AreaSDU).filter_by(personnel_id=personnel_id).delete()

    # 上级领导引用置空
    db.query(Personnel).filter_by(leader_id=personnel_id).update({"leader_id": None})

    db.delete(p)
    db.commit()
    return {"status": "ok"}


@app.get("/personnel/{personnel_id}/status", response_model=PersonnelStatusOut, tags=["人员"])
def get_personnel_status(personnel_id: uuid.UUID, db: Session = Depends(get_db)):
    s = db.query(PersonnelStatus).filter_by(personnel_id=personnel_id).first()
    if not s:
        raise HTTPException(404, "人员状态不存在")
    return s


# ============================================================
# 机种管理
# ============================================================
@app.post("/models", response_model=ModelOut, tags=["机种"])
def create_model(data: ModelCreate, db: Session = Depends(get_db)):
    m = Model(**data.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@app.get("/models", response_model=List[ModelOut], tags=["机种"])
def list_models(
    model_type: str = None,
    product_type: str = None,
    db: Session = Depends(get_db),
):
    q = db.query(Model)
    if model_type:
        q = q.filter(Model.model_type == model_type)
    if product_type:
        q = q.filter(Model.product_type == product_type)
    return q.all()


@app.get("/models/{model_id}", response_model=ModelOut, tags=["机种"])
def get_model(model_id: uuid.UUID, db: Session = Depends(get_db)):
    m = db.query(Model).filter_by(id=model_id).first()
    if not m:
        raise HTTPException(404, "机种不存在")
    return m


@app.put("/models/{model_id}", response_model=ModelOut, tags=["机种"])
def update_model(model_id: uuid.UUID, data: ModelUpdate, db: Session = Depends(get_db)):
    m = db.query(Model).filter_by(id=model_id).first()
    if not m:
        raise HTTPException(404, "机种不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(m, key, value)
    db.commit()
    db.refresh(m)
    return m


@app.delete("/models/{model_id}", tags=["机种"])
def delete_model(model_id: uuid.UUID, db: Session = Depends(get_db)):
    m = db.query(Model).filter_by(id=model_id).first()
    if not m:
        raise HTTPException(404, "机种不存在")
    db.delete(m)
    db.commit()
    return {"status": "ok"}


@app.post("/models/{model_id}/stations/{station_id}", tags=["机种"])
def assign_model_station(
    model_id: uuid.UUID,
    station_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    link = ModelStation(model_id=model_id, station_id=station_id)
    db.add(link)
    db.commit()
    return {"status": "ok"}


@app.delete("/models/{model_id}/stations/{station_id}", tags=["机种"])
def remove_model_station(
    model_id: uuid.UUID,
    station_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    link = db.query(ModelStation).filter_by(model_id=model_id, station_id=station_id).first()
    if not link:
        raise HTTPException(404, "关联不存在")
    db.delete(link)
    db.commit()
    return {"status": "ok"}


@app.post("/models/{model_id}/personnel/{personnel_id}", tags=["机种"])
def assign_model_personnel(
    model_id: uuid.UUID,
    personnel_id: uuid.UUID,
    role: str = "owner",
    db: Session = Depends(get_db),
):
    link = PersonnelModel(model_id=model_id, personnel_id=personnel_id, role=role)
    db.add(link)
    db.commit()
    return {"status": "ok"}


@app.delete("/models/{model_id}/personnel/{personnel_id}", tags=["机种"])
def remove_model_personnel(
    model_id: uuid.UUID,
    personnel_id: uuid.UUID,
    role: str = "owner",
    db: Session = Depends(get_db),
):
    link = db.query(PersonnelModel).filter_by(model_id=model_id, personnel_id=personnel_id, role=role).first()
    if not link:
        raise HTTPException(404, "关联不存在")
    db.delete(link)
    db.commit()
    return {"status": "ok"}


# ============================================================
# 区域 / 线体 / 站别
# ============================================================
@app.post("/areas", response_model=AreaOut, tags=["区域"])
def create_area(data: AreaCreate, db: Session = Depends(get_db)):
    a = Area(**data.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


@app.get("/areas", response_model=List[AreaOut], tags=["区域"])
def list_areas(db: Session = Depends(get_db)):
    factory_order = case(
        (Area.factory == '一厂', 1),
        (Area.factory == '二厂', 2),
        (Area.factory == '三厂', 3),
        (Area.factory == '四厂', 4),
        else_=99,
    )
    return db.query(Area).order_by(factory_order, Area.code).all()


@app.put("/areas/{area_id}", response_model=AreaOut, tags=["区域"])
def update_area(area_id: uuid.UUID, data: AreaUpdate, db: Session = Depends(get_db)):
    a = db.query(Area).filter_by(id=area_id).first()
    if not a:
        raise HTTPException(404, "区域不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(a, key, value)
    db.commit()
    db.refresh(a)
    return a


@app.delete("/areas/{area_id}", tags=["区域"])
def delete_area(area_id: uuid.UUID, db: Session = Depends(get_db)):
    a = db.query(Area).filter_by(id=area_id).first()
    if not a:
        raise HTTPException(404, "区域不存在")
    db.delete(a)
    db.commit()
    return {"status": "ok"}


# ============================================================
# 区域-SDU 多对多管理（支持每区域多个白班/夜班SDU）
# ============================================================
@app.get("/areas/{area_id}/sdus", response_model=List[AreaSDUOut], tags=["区域-SDU"])
def list_area_sdus(area_id: uuid.UUID, db: Session = Depends(get_db)):
    return db.query(AreaSDU).filter_by(area_id=area_id).all()


@app.get("/areas-sdus", response_model=List[AreaSDUOut], tags=["区域-SDU"])
def list_all_area_sdus(db: Session = Depends(get_db)):
    """获取所有区域的SDU列表（供管理页面整体使用）"""
    return db.query(AreaSDU).all()


@app.post("/areas/{area_id}/sdus", response_model=AreaSDUOut, tags=["区域-SDU"])
def add_area_sdu(area_id: uuid.UUID, data: AreaSDUCreate, db: Session = Depends(get_db)):
    # 检查区域存在
    a = db.query(Area).filter_by(id=area_id).first()
    if not a:
        raise HTTPException(404, "区域不存在")
    if data.shift not in ("day", "night"):
        raise HTTPException(400, "shift 必须为 'day' 或 'night'")
    # 检查人员存在
    p = db.query(Personnel).filter_by(id=data.personnel_id).first()
    if not p:
        raise HTTPException(404, "人员不存在")
    # 检查是否重复
    existing = db.query(AreaSDU).filter_by(
        area_id=area_id, personnel_id=data.personnel_id, shift=data.shift
    ).first()
    if existing:
        raise HTTPException(400, "该人员已在此区域的该班次中")
    sdu = AreaSDU(area_id=area_id, personnel_id=data.personnel_id, shift=data.shift)
    db.add(sdu)
    db.commit()
    db.refresh(sdu)
    return sdu


@app.delete("/areas/{area_id}/sdus/{sdu_id}", tags=["区域-SDU"])
def remove_area_sdu(area_id: uuid.UUID, sdu_id: uuid.UUID, db: Session = Depends(get_db)):
    sdu = db.query(AreaSDU).filter_by(id=sdu_id, area_id=area_id).first()
    if not sdu:
        raise HTTPException(404, "SDU记录不存在")
    db.delete(sdu)
    db.commit()
    return {"status": "ok"}


@app.post("/lines", response_model=LineOut, tags=["线体"])
def create_line(data: LineCreate, db: Session = Depends(get_db)):
    line = ProductionLine(**data.model_dump())
    db.add(line)
    db.commit()
    db.refresh(line)
    return line


@app.get("/lines", response_model=List[LineOut], tags=["线体"])
def list_lines(area_id: uuid.UUID = None, db: Session = Depends(get_db)):
    q = db.query(ProductionLine)
    if area_id:
        q = q.filter_by(area_id=area_id)
    return q.all()


@app.put("/lines/{line_id}", response_model=LineOut, tags=["线体"])
def update_line(line_id: uuid.UUID, data: LineUpdate, db: Session = Depends(get_db)):
    line = db.query(ProductionLine).filter_by(id=line_id).first()
    if not line:
        raise HTTPException(404, "线体不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(line, key, value)
    db.commit()
    db.refresh(line)
    return line


@app.delete("/lines/{line_id}", tags=["线体"])
def delete_line(line_id: uuid.UUID, db: Session = Depends(get_db)):
    line = db.query(ProductionLine).filter_by(id=line_id).first()
    if not line:
        raise HTTPException(404, "线体不存在")
    # 解除关联工单的线体引用（保留工单数据）
    db.query(WorkOrder).filter_by(line_id=line_id).update({WorkOrder.line_id: None})
    db.delete(line)
    db.commit()
    return {"status": "ok"}


@app.post("/lines/{line_id}/stations/{station_id}", tags=["线体"])
def assign_line_station(
    line_id: uuid.UUID,
    station_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    link = LineStation(line_id=line_id, station_id=station_id)
    db.add(link)
    db.commit()
    return {"status": "ok"}


@app.delete("/lines/{line_id}/stations/{station_id}", tags=["线体"])
def remove_line_station(
    line_id: uuid.UUID,
    station_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    link = db.query(LineStation).filter_by(line_id=line_id, station_id=station_id).first()
    if not link:
        raise HTTPException(404, "关联不存在")
    db.delete(link)
    db.commit()
    return {"status": "ok"}


@app.post("/stations", response_model=StationOut, tags=["站别"])
def create_station(data: StationCreate, db: Session = Depends(get_db)):
    s = Station(**data.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@app.get("/stations", response_model=List[StationOut], tags=["站别"])
def list_stations(db: Session = Depends(get_db)):
    return db.query(Station).all()


@app.put("/stations/{station_id}", response_model=StationOut, tags=["站别"])
def update_station(station_id: uuid.UUID, data: StationUpdate, db: Session = Depends(get_db)):
    s = db.query(Station).filter_by(id=station_id).first()
    if not s:
        raise HTTPException(404, "站别不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(s, key, value)
    db.commit()
    db.refresh(s)
    return s


@app.delete("/stations/{station_id}", tags=["站别"])
def delete_station(station_id: uuid.UUID, db: Session = Depends(get_db)):
    s = db.query(Station).filter_by(id=station_id).first()
    if not s:
        raise HTTPException(404, "站别不存在")
    db.delete(s)
    db.commit()
    return {"status": "ok"}


# ============================================================
# 人员-区域/线体关联
# ============================================================
@app.post("/personnel/{personnel_id}/areas/{area_id}", tags=["关联"])
def assign_personnel_area(
    personnel_id: uuid.UUID,
    area_id: uuid.UUID,
    is_primary: bool = True,
    db: Session = Depends(get_db),
):
    link = PersonnelArea(
        personnel_id=personnel_id,
        area_id=area_id,
        is_primary=is_primary,
    )
    db.add(link)
    db.commit()
    return {"status": "ok"}


@app.post("/personnel/{personnel_id}/lines/{line_id}", tags=["关联"])
def assign_personnel_line(
    personnel_id: uuid.UUID,
    line_id: uuid.UUID,
    role_on_line: str = "owner",
    db: Session = Depends(get_db),
):
    link = PersonnelLine(
        personnel_id=personnel_id,
        line_id=line_id,
        role_on_line=role_on_line,
    )
    db.add(link)
    db.commit()
    return {"status": "ok"}


# ============================================================
# 工单
# ============================================================
def _generate_order_no() -> str:
    return f"WO{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"


@app.post("/work-orders", response_model=WorkOrderOut, tags=["工单"])
def create_work_order(data: WorkOrderCreate, db: Session = Depends(get_db)):
    wo = WorkOrder(
        order_no=_generate_order_no(),
        **data.model_dump(),
    )
    db.add(wo)
    db.commit()
    db.refresh(wo)
    return wo


@app.get("/work-orders", response_model=List[WorkOrderOut], tags=["工单"])
def list_work_orders(
    status: str = None,
    order_type: str = None,
    line_id: uuid.UUID = None,
    db: Session = Depends(get_db),
):
    q = db.query(WorkOrder)
    if status:
        q = q.filter_by(status=status)
    if order_type:
        q = q.filter_by(order_type=order_type)
    if line_id:
        q = q.filter_by(line_id=line_id)
    return q.order_by(WorkOrder.created_at.desc()).all()


@app.get("/work-orders/{order_id}", response_model=WorkOrderOut, tags=["工单"])
def get_work_order(order_id: uuid.UUID, db: Session = Depends(get_db)):
    wo = db.query(WorkOrder).filter_by(id=order_id).first()
    if not wo:
        raise HTTPException(404, "工单不存在")
    return wo


@app.post("/work-orders/{order_id}/arrive", response_model=WorkOrderOut, tags=["工单"])
def mark_arrived(order_id: uuid.UUID, db: Session = Depends(get_db)):
    wo = db.query(WorkOrder).filter_by(id=order_id).first()
    if not wo:
        raise HTTPException(404, "工单不存在")
    wo.status = "arrived"
    wo.arrived_at = datetime.now()
    db.commit()
    db.refresh(wo)
    return wo


@app.post("/work-orders/{order_id}/process", response_model=WorkOrderOut, tags=["工单"])
def mark_processing(order_id: uuid.UUID, db: Session = Depends(get_db)):
    wo = db.query(WorkOrder).filter_by(id=order_id).first()
    if not wo:
        raise HTTPException(404, "工单不存在")
    wo.status = "processing"
    db.commit()
    db.refresh(wo)
    return wo


@app.post("/work-orders/{order_id}/close", response_model=WorkOrderOut, tags=["工单"])
def close_work_order(order_id: uuid.UUID, reason: str = "", db: Session = Depends(get_db)):
    wo = db.query(WorkOrder).filter_by(id=order_id).first()
    if not wo:
        raise HTTPException(404, "工单不存在")
    wo.status = "closed"
    wo.closed_at = datetime.now()
    wo.close_reason = reason

    # 恢复兜底派遣人员状态
    fallback = FallbackEngine(db)
    fallback.restore_fallback_personnel(wo.id)

    # 释放派遣人状态
    if wo.assigned_to:
        status = db.query(PersonnelStatus).filter_by(personnel_id=wo.assigned_to).first()
        if status and status.current_work_order_id == wo.id:
            status.status = "idle"
            status.current_work_order_id = None

    db.commit()
    db.refresh(wo)
    return wo


# ============================================================
# 排除池
# ============================================================
@app.get("/exclusion", response_model=ExclusionResult, tags=["排除池"])
def get_exclusion_pool(
    work_order_id: uuid.UUID = None,
    db: Session = Depends(get_db),
):
    engine_inst = ExclusionEngine(db)
    wo = None
    if work_order_id:
        wo = db.query(WorkOrder).filter_by(id=work_order_id).first()
    result = engine_inst.get_all_excluded(wo)
    return ExclusionResult(**result)


@app.get("/exclusion/eligible", response_model=List[uuid.UUID], tags=["排除池"])
def get_eligible_personnel(
    work_order_id: uuid.UUID = None,
    db: Session = Depends(get_db),
):
    engine_inst = ExclusionEngine(db)
    wo = None
    if work_order_id:
        wo = db.query(WorkOrder).filter_by(id=work_order_id).first()
    return engine_inst.get_eligible_personnel(wo)


# ============================================================
# 自动派遣
# ============================================================
@app.post("/dispatch/auto", response_model=DispatchLogOut, tags=["派遣"])
def auto_dispatch(work_order_id: uuid.UUID, db: Session = Depends(get_db)):
    wo = db.query(WorkOrder).filter_by(id=work_order_id).first()
    if not wo:
        raise HTTPException(404, "工单不存在")
    if wo.status not in ("pending",):
        raise HTTPException(400, f"工单状态 {wo.status} 不允许自动派遣")

    dispatch_engine = DispatchEngine(db)
    log = dispatch_engine.auto_dispatch(wo)
    if not log:
        raise HTTPException(404, "无可派遣人员")
    return log


# ============================================================
# 手动派遣
# ============================================================
@app.post("/dispatch/manual", response_model=DispatchLogOut, tags=["派遣"])
def manual_dispatch(data: ManualDispatchRequest, db: Session = Depends(get_db)):
    wo = db.query(WorkOrder).filter_by(id=data.work_order_id).first()
    if not wo:
        raise HTTPException(404, "工单不存在")

    dispatch_engine = DispatchEngine(db)
    log = dispatch_engine.manual_dispatch(wo, data.target_personnel_id)
    return log


# ============================================================
# 兜底派遣
# ============================================================
@app.post("/dispatch/fallback", response_model=DispatchLogOut, tags=["派遣"])
def fallback_dispatch(work_order_id: uuid.UUID, db: Session = Depends(get_db)):
    wo = db.query(WorkOrder).filter_by(id=work_order_id).first()
    if not wo:
        raise HTTPException(404, "工单不存在")

    fallback_engine = FallbackEngine(db)
    log = fallback_engine.attempt_fallback(wo)
    if not log:
        raise HTTPException(404, "完全无人可派遣，需老鹰电话汇报Lead/老板")
    return log


@app.post("/dispatch/fallback/release-timeout", tags=["派遣"])
def release_timeout_work_orders(db: Session = Depends(get_db)):
    """释放超时的自主工单人员"""
    fallback_engine = FallbackEngine(db)
    released = fallback_engine.auto_release_timeout_work_orders()
    return {"released": released}


# ============================================================
# 拒单
# ============================================================
@app.post("/rejection/personnel", response_model=RejectionRecordOut, tags=["拒单"])
def reject_by_personnel(data: RejectionRequest, db: Session = Depends(get_db)):
    wo = db.query(WorkOrder).filter_by(id=data.work_order_id).first()
    if not wo:
        raise HTTPException(404, "工单不存在")

    rejection_engine = RejectionEngine(db)
    try:
        record = rejection_engine.reject_by_personnel(
            wo,
            data.personnel_id or wo.assigned_to,
            data.reason,
            data.noted_personnel,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    return record


@app.post("/rejection/eagle", response_model=RejectionRecordOut, tags=["拒单"])
def reject_by_eagle(
    data: RejectionRequest,
    eagle_id: uuid.UUID = None,
    db: Session = Depends(get_db),
):
    wo = db.query(WorkOrder).filter_by(id=data.work_order_id).first()
    if not wo:
        raise HTTPException(404, "工单不存在")

    rejection_engine = RejectionEngine(db)
    try:
        record = rejection_engine.reject_by_eagle(
            wo,
            eagle_id or data.personnel_id,
            data.reason,
            data.noted_personnel,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    return record


@app.get("/rejection/{work_order_id}", response_model=List[RejectionRecordOut], tags=["拒单"])
def get_rejection_history(work_order_id: uuid.UUID, db: Session = Depends(get_db)):
    engine_inst = RejectionEngine(db)
    return engine_inst.get_rejection_history(work_order_id)


# ============================================================
# 支援
# ============================================================
@app.post("/support/request", response_model=SupportRecordOut, tags=["支援"])
def request_support(data: SupportRequest, db: Session = Depends(get_db)):
    wo = db.query(WorkOrder).filter_by(id=data.work_order_id).first()
    if not wo:
        raise HTTPException(404, "工单不存在")

    support_engine = SupportEngine(db)
    record = support_engine.request_support(wo, data.requester_id, data.reason)
    return record


@app.post("/support/{support_id}/dispatch", response_model=DispatchLogOut, tags=["支援"])
def dispatch_support(support_id: uuid.UUID, db: Session = Depends(get_db)):
    from models.tables import SupportRecord
    record = db.query(SupportRecord).filter_by(id=support_id).first()
    if not record:
        raise HTTPException(404, "支援记录不存在")

    support_engine = SupportEngine(db)
    log = support_engine.dispatch_support(record)
    if not log:
        raise HTTPException(404, "无可派遣的支援人员")
    return log


@app.post("/support/{support_id}/complete", tags=["支援"])
def complete_support(
    support_id: uuid.UUID,
    personnel_id: uuid.UUID = None,
    db: Session = Depends(get_db),
):
    from models.tables import SupportRecord
    record = db.query(SupportRecord).filter_by(id=support_id).first()
    if not record:
        raise HTTPException(404, "支援记录不存在")

    support_engine = SupportEngine(db)
    support_engine.complete_support(support_id, personnel_id or record.support_personnel_id)
    return {"status": "completed"}


@app.get("/support/check-timeout", tags=["支援"])
def check_support_timeout(db: Session = Depends(get_db)):
    """检查需要支援的超时工单"""
    support_engine = SupportEngine(db)
    return support_engine.auto_check_support_needed()


# ============================================================
# 呼叫失败处理
# ============================================================
@app.post("/call/record", response_model=CallRecordOut, tags=["呼叫"])
def record_call(data: CallRecordCreate, db: Session = Depends(get_db)):
    handler = FailureHandler(db)
    record = handler.record_call(
        data.dispatch_log_id,
        data.method,
        data.result,
        data.duration_sec,
    )
    return record


@app.post("/call/{dispatch_log_id}/check-failed", tags=["呼叫"])
def check_call_failed(dispatch_log_id: uuid.UUID, db: Session = Depends(get_db)):
    handler = FailureHandler(db)
    failed = handler.check_call_failed(dispatch_log_id)
    return {"failed": failed}


@app.post("/dispatch/{dispatch_log_id}/handle-failure", response_model=DispatchLogOut, tags=["呼叫"])
def handle_dispatch_failure(dispatch_log_id: uuid.UUID, db: Session = Depends(get_db)):
    handler = FailureHandler(db)
    new_log = handler.handle_failure(dispatch_log_id)
    if not new_log:
        raise HTTPException(404, "无法顺延派遣，无可用人员")
    return new_log


@app.get("/failure/{work_order_id}", tags=["呼叫"])
def get_failure_history(work_order_id: uuid.UUID, db: Session = Depends(get_db)):
    handler = FailureHandler(db)
    return handler.get_failure_history(work_order_id)


# ============================================================
# 就餐时间管理
# ============================================================
@app.post("/meal-times", response_model=MealTimeOut, tags=["就餐时间"])
def create_meal_time(data: MealTimeCreate, db: Session = Depends(get_db)):
    existing = db.query(MealTime).filter_by(personnel_id=data.personnel_id).first()
    if existing:
        raise HTTPException(400, "该人员已有就餐时间配置")
    mt = MealTime(**data.model_dump())
    db.add(mt)
    db.commit()
    db.refresh(mt)
    return mt


@app.get("/meal-times", response_model=List[MealTimeWithPersonnelOut], tags=["就餐时间"])
def list_meal_times(shift_type: str = None, db: Session = Depends(get_db)):
    q = db.query(MealTime)
    if shift_type:
        q = q.filter(MealTime.shift_type == shift_type)
    results = q.all()
    out = []
    for mt in results:
        p = db.query(Personnel).filter_by(id=mt.personnel_id).first()
        out.append(MealTimeWithPersonnelOut(
            id=mt.id,
            personnel_id=mt.personnel_id,
            shift_type=mt.shift_type,
            day_lunch_start=mt.day_lunch_start,
            day_lunch_end=mt.day_lunch_end,
            day_dinner_start=mt.day_dinner_start,
            day_dinner_end=mt.day_dinner_end,
            night_lunch_start=mt.night_lunch_start,
            night_lunch_end=mt.night_lunch_end,
            night_dinner_start=mt.night_dinner_start,
            night_dinner_end=mt.night_dinner_end,
            is_exempt=mt.is_exempt,
            created_at=mt.created_at,
            updated_at=mt.updated_at,
            personnel_name=p.name if p else None,
            job_number=p.job_number if p else None,
        ))
    return out


@app.get("/meal-times/{personnel_id}", response_model=MealTimeOut, tags=["就餐时间"])
def get_meal_time(personnel_id: uuid.UUID, db: Session = Depends(get_db)):
    mt = db.query(MealTime).filter_by(personnel_id=personnel_id).first()
    if not mt:
        raise HTTPException(404, "该人员无就餐时间配置")
    return mt


@app.put("/meal-times/{personnel_id}", response_model=MealTimeOut, tags=["就餐时间"])
def update_meal_time(personnel_id: uuid.UUID, data: MealTimeUpdate, db: Session = Depends(get_db)):
    mt = db.query(MealTime).filter_by(personnel_id=personnel_id).first()
    if not mt:
        raise HTTPException(404, "该人员无就餐时间配置")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(mt, key, value)
    db.commit()
    db.refresh(mt)
    return mt


@app.delete("/meal-times/{personnel_id}", tags=["就餐时间"])
def delete_meal_time(personnel_id: uuid.UUID, db: Session = Depends(get_db)):
    mt = db.query(MealTime).filter_by(personnel_id=personnel_id).first()
    if not mt:
        raise HTTPException(404, "该人员无就餐时间配置")
    db.delete(mt)
    db.commit()
    return {"status": "ok"}


@app.get("/meal-times-check/{personnel_id}", tags=["就餐时间"])
def check_meal_time_now(personnel_id: uuid.UUID, db: Session = Depends(get_db)):
    """检查指定人员当前是否在就餐时段"""
    from core.exclusion import ExclusionEngine
    engine = ExclusionEngine(db)
    is_meal = engine.is_personnel_in_meal_time(personnel_id)
    return {"personnel_id": str(personnel_id), "is_meal_time": is_meal}


@app.get("/meal-rotation-alert", tags=["就餐时间"])
def get_meal_rotation_alert(db: Session = Depends(get_db)):
    """获取就餐轮岗预警列表"""
    fallback_engine = FallbackEngine(db)
    alerts = fallback_engine.check_meal_rotation_alert()
    return alerts


# ============================================================
# 人员-区域关联 (增删查)
# ============================================================
@app.get("/personnel/{personnel_id}/areas", response_model=List[PersonnelAreaOut], tags=["关联"])
def list_personnel_areas(personnel_id: uuid.UUID, db: Session = Depends(get_db)):
    """查询人员关联区域（含手动关联 + SDU自动同步）"""
    area_ids = set()
    result = []
    # 1. 手动关联（personnel_areas 表）
    links = db.query(PersonnelArea).filter_by(personnel_id=personnel_id).all()
    for link in links:
        area = db.query(Area).filter_by(id=link.area_id).first()
        result.append(PersonnelAreaOut(
            id=link.id, personnel_id=link.personnel_id,
            area_id=link.area_id, is_primary=link.is_primary,
            area_name=area.name if area else None,
            area_code=area.code if area else None,
            source="manual",
        ))
        area_ids.add(str(link.area_id))
    # 2. SDU 自动同步（area_sdus 表）
    sdus = db.query(AreaSDU).filter_by(personnel_id=personnel_id).all()
    for sdu in sdus:
        if str(sdu.area_id) in area_ids:
            continue
        area = db.query(Area).filter_by(id=sdu.area_id).first()
        result.append(PersonnelAreaOut(
            id=sdu.id, personnel_id=personnel_id,
            area_id=sdu.area_id, is_primary=True,
            area_name=area.name if area else None,
            area_code=area.code if area else None,
            source="sdu",
        ))
        area_ids.add(str(sdu.area_id))
    return result


@app.delete("/personnel/{personnel_id}/areas/{area_id}", tags=["关联"])
def remove_personnel_area(
    personnel_id: uuid.UUID,
    area_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    link = db.query(PersonnelArea).filter_by(personnel_id=personnel_id, area_id=area_id).first()
    if not link:
        raise HTTPException(404, "关联不存在")
    db.delete(link)
    db.commit()
    return {"status": "ok"}


# ============================================================
# 人员-线体关联 (增删查)
# ============================================================
@app.get("/personnel/{personnel_id}/lines", response_model=List[PersonnelLineOut], tags=["关联"])
def list_personnel_lines(personnel_id: uuid.UUID, db: Session = Depends(get_db)):
    """查询人员关联线体（含手动关联 + 机种自动同步）"""
    line_ids = set()
    result = []
    # 1. 手动关联（personnel_lines 表）
    links = db.query(PersonnelLine).filter_by(personnel_id=personnel_id).all()
    for link in links:
        line = db.query(ProductionLine).filter_by(id=link.line_id).first()
        result.append(PersonnelLineOut(
            id=link.id, personnel_id=link.personnel_id,
            line_id=link.line_id, role_on_line=link.role_on_line,
            line_name=line.line_name if line else None,
            line_code=line.line_code if line else None,
            source="manual",
        ))
        line_ids.add(str(link.line_id))
    # 2. 机种自动同步（personnel_models → production_lines）
    model_links = db.query(PersonnelModel).filter_by(personnel_id=personnel_id).all()
    if model_links:
        model_ids = [ml.model_id for ml in model_links]
        model_lines = db.query(ProductionLine).filter(ProductionLine.model_id.in_(model_ids)).all()
        for line in model_lines:
            if str(line.id) in line_ids:
                continue
            result.append(PersonnelLineOut(
                id=uuid.uuid4(), personnel_id=personnel_id,
                line_id=line.id, role_on_line="owner",
                line_name=line.line_name,
                line_code=line.line_code,
                source="model",
            ))
            line_ids.add(str(line.id))
    return result


@app.delete("/personnel/{personnel_id}/lines/{line_id}", tags=["关联"])
def remove_personnel_line(
    personnel_id: uuid.UUID,
    line_id: uuid.UUID,
    role_on_line: str = "owner",
    db: Session = Depends(get_db),
):
    link = db.query(PersonnelLine).filter_by(personnel_id=personnel_id, line_id=line_id, role_on_line=role_on_line).first()
    if not link:
        raise HTTPException(404, "关联不存在")
    db.delete(link)
    db.commit()
    return {"status": "ok"}


# ============================================================
# 人员-机种关联（机种负责人）查询
# ============================================================
@app.get("/personnel/{personnel_id}/models", response_model=List[PersonnelModelOut], tags=["关联"])
def list_personnel_models(personnel_id: uuid.UUID, db: Session = Depends(get_db)):
    links = db.query(PersonnelModel).filter_by(personnel_id=personnel_id).all()
    result = []
    for link in links:
        p = db.query(Personnel).filter_by(id=link.personnel_id).first()
        m = db.query(Model).filter_by(id=link.model_id).first()
        result.append(PersonnelModelOut(
            id=link.id, personnel_id=link.personnel_id,
            model_id=link.model_id, role=link.role,
            personnel_name=p.name if p else None,
            model_name=m.model_name if m else None,
            model_code=m.model_code if m else None,
        ))
    return result


@app.post("/personnel/{personnel_id}/models/{model_id}", tags=["关联"])
def assign_personnel_model(
    personnel_id: uuid.UUID,
    model_id: uuid.UUID,
    role: str = "owner",
    db: Session = Depends(get_db),
):
    """人员侧添加机种关联（自动同步该机种下所有线体）"""
    existing = db.query(PersonnelModel).filter_by(
        personnel_id=personnel_id, model_id=model_id, role=role
    ).first()
    if existing:
        raise HTTPException(400, "该机种已关联")
    link = PersonnelModel(personnel_id=personnel_id, model_id=model_id, role=role)
    db.add(link)
    db.commit()
    return {"status": "ok"}


@app.delete("/personnel/{personnel_id}/models/{model_id}", tags=["关联"])
def remove_personnel_model(
    personnel_id: uuid.UUID,
    model_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    """人员侧移除机种关联"""
    links = db.query(PersonnelModel).filter_by(personnel_id=personnel_id, model_id=model_id).all()
    if not links:
        raise HTTPException(404, "关联不存在")
    for link in links:
        db.delete(link)
    db.commit()
    return {"status": "ok"}


@app.get("/models/{model_id}/personnel", response_model=List[PersonnelModelOut], tags=["机种"])
def list_model_personnel(model_id: uuid.UUID, db: Session = Depends(get_db)):
    links = db.query(PersonnelModel).filter_by(model_id=model_id).all()
    result = []
    for link in links:
        p = db.query(Personnel).filter_by(id=link.personnel_id).first()
        m = db.query(Model).filter_by(id=link.model_id).first()
        result.append(PersonnelModelOut(
            id=link.id, personnel_id=link.personnel_id,
            model_id=link.model_id, role=link.role,
            personnel_name=p.name if p else None,
            model_name=m.model_name if m else None,
            model_code=m.model_code if m else None,
        ))
    return result


@app.get("/models/{model_id}/stations", tags=["机种"])
def list_model_stations(model_id: uuid.UUID, db: Session = Depends(get_db)):
    links = db.query(ModelStation).filter_by(model_id=model_id).all()
    result = []
    for link in links:
        s = db.query(Station).filter_by(id=link.station_id).first()
        result.append({
            "id": link.id,
            "model_id": str(link.model_id),
            "station_id": str(link.station_id),
            "station_code": s.station_code if s else None,
            "station_name": s.station_name if s else None,
        })
    return result


@app.get("/lines/{line_id}/stations", tags=["线体"])
def list_line_stations(line_id: uuid.UUID, db: Session = Depends(get_db)):
    links = db.query(LineStation).filter_by(line_id=line_id).all()
    result = []
    for link in links:
        s = db.query(Station).filter_by(id=link.station_id).first()
        result.append({
            "id": link.id,
            "line_id": str(link.line_id),
            "station_id": str(link.station_id),
            "station_code": s.station_code if s else None,
            "station_name": s.station_name if s else None,
        })
    return result


# ============================================================
# 人员状态修改
# ============================================================
@app.put("/personnel/{personnel_id}/status", response_model=PersonnelStatusOut, tags=["人员"])
def update_personnel_status(
    personnel_id: uuid.UUID,
    status: str = "idle",
    not_dispatchable_until: datetime = None,
    db: Session = Depends(get_db),
):
    s = db.query(PersonnelStatus).filter_by(personnel_id=personnel_id).first()
    if not s:
        raise HTTPException(404, "人员状态不存在")
    s.status = status
    if not_dispatchable_until:
        s.not_dispatchable_until = not_dispatchable_until
    elif status == "idle":
        s.not_dispatchable_until = None
        s.current_work_order_id = None
    db.commit()
    db.refresh(s)
    return s


# ============================================================
# 系统配置管理
# ============================================================
@app.get("/system-config", response_model=List[SystemConfigOut], tags=["系统配置"])
def list_system_config(db: Session = Depends(get_db)):
    return db.query(SystemConfig).all()


@app.post("/system-config", response_model=SystemConfigOut, tags=["系统配置"])
def create_system_config(data: SystemConfigCreate, db: Session = Depends(get_db)):
    existing = db.query(SystemConfig).filter_by(config_key=data.config_key).first()
    if existing:
        raise HTTPException(400, f"配置项 {data.config_key} 已存在")
    c = SystemConfig(**data.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@app.put("/system-config/{config_key}", response_model=SystemConfigOut, tags=["系统配置"])
def update_system_config(config_key: str, data: SystemConfigUpdate, db: Session = Depends(get_db)):
    c = db.query(SystemConfig).filter_by(config_key=config_key).first()
    if not c:
        raise HTTPException(404, "配置项不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(c, key, value)
    db.commit()
    db.refresh(c)
    return c


@app.delete("/system-config/{config_key}", tags=["系统配置"])
def delete_system_config(config_key: str, db: Session = Depends(get_db)):
    c = db.query(SystemConfig).filter_by(config_key=config_key).first()
    if not c:
        raise HTTPException(404, "配置项不存在")
    db.delete(c)
    db.commit()
    return {"status": "ok"}


# ============================================================
# 考勤刷卡管理
# ============================================================
@app.post("/attendance-swipes", response_model=AttendanceSwipeOut, tags=["考勤"])
def create_attendance_swipe(data: AttendanceSwipeCreate, db: Session = Depends(get_db)):
    p = db.query(Personnel).filter_by(id=data.personnel_id).first()
    if not p:
        raise HTTPException(404, "人员不存在")
    sw = AttendanceSwipe(**data.model_dump())
    db.add(sw)
    # 更新人员状态中的最后刷卡时间
    ps = db.query(PersonnelStatus).filter_by(personnel_id=data.personnel_id).first()
    if ps:
        ps.last_swipe_time = datetime.now()
        if data.direction == "in":
            # 如果之前未刷卡，改为空闲
            if ps.status == "not_attended":
                ps.status = "idle"
    db.commit()
    db.refresh(sw)
    return sw


@app.get("/attendance-swipes", response_model=List[AttendanceSwipeWithPersonnelOut], tags=["考勤"])
def list_attendance_swipes(
    personnel_id: uuid.UUID = None,
    limit: int = 200,
    db: Session = Depends(get_db),
):
    q = db.query(AttendanceSwipe)
    if personnel_id:
        q = q.filter_by(personnel_id=personnel_id)
    swipes = q.order_by(AttendanceSwipe.swipe_time.desc()).limit(limit).all()
    result = []
    for sw in swipes:
        p = db.query(Personnel).filter_by(id=sw.personnel_id).first()
        result.append(AttendanceSwipeWithPersonnelOut(
            id=sw.id, personnel_id=sw.personnel_id,
            swipe_time=sw.swipe_time, gate_code=sw.gate_code,
            direction=sw.direction,
            personnel_name=p.name if p else None,
            job_number=p.job_number if p else None,
        ))
    return result


@app.delete("/attendance-swipes/{swipe_id}", tags=["考勤"])
def delete_attendance_swipe(swipe_id: uuid.UUID, db: Session = Depends(get_db)):
    sw = db.query(AttendanceSwipe).filter_by(id=swipe_id).first()
    if not sw:
        raise HTTPException(404, "刷卡记录不存在")
    db.delete(sw)
    db.commit()
    return {"status": "ok"}


# ============================================================
# 兜底派遣日志查询
# ============================================================
@app.get("/fallback-logs", response_model=List[FallbackDispatchLogOut], tags=["派遣"])
def list_fallback_logs(
    work_order_id: uuid.UUID = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    q = db.query(FallbackDispatchLog)
    if work_order_id:
        q = q.filter_by(work_order_id=work_order_id)
    return q.order_by(FallbackDispatchLog.released_at.desc()).limit(limit).all()


# ============================================================
# 支援记录查询
# ============================================================
@app.get("/support/records", response_model=List[SupportRecordWithNamesOut], tags=["支援"])
def list_support_records(
    status: str = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    q = db.query(SupportRecord)
    if status:
        q = q.filter_by(status=status)
    records = q.order_by(SupportRecord.requested_at.desc()).limit(limit).all()
    result = []
    for r in records:
        req = db.query(Personnel).filter_by(id=r.requester_id).first()
        sup = db.query(Personnel).filter_by(id=r.support_personnel_id).first() if r.support_personnel_id else None
        wo = db.query(WorkOrder).filter_by(id=r.work_order_id).first()
        result.append(SupportRecordWithNamesOut(
            id=r.id, work_order_id=r.work_order_id,
            requester_id=r.requester_id,
            support_personnel_id=r.support_personnel_id,
            support_reason=r.support_reason,
            status=r.status,
            requested_at=r.requested_at,
            completed_at=r.completed_at,
            requester_name=req.name if req else None,
            support_personnel_name=sup.name if sup else None,
            order_no=wo.order_no if wo else None,
        ))
    return result


# ============================================================
# 通道管理
# ============================================================
@app.post("/line-station-channels", response_model=LineStationChannelOut, tags=["通道"])
def create_line_station_channel(data: LineStationChannelCreate, db: Session = Depends(get_db)):
    existing = db.query(LineStationChannel).filter_by(
        model_id=data.model_id, line_category=data.line_category,
        station_id=data.station_id
    ).first()
    if existing:
        raise HTTPException(400, "该机种-机种类型-站别的通道配置已存在")
    ch = LineStationChannel(**data.model_dump())
    db.add(ch)
    db.commit()
    db.refresh(ch)
    return ch


@app.get("/line-station-channels", response_model=List[LineStationChannelWithNamesOut], tags=["通道"])
def list_line_station_channels(
    model_id: uuid.UUID = None,
    db: Session = Depends(get_db),
):
    q = db.query(LineStationChannel)
    if model_id:
        q = q.filter_by(model_id=model_id)
    channels = q.all()
    result = []
    for ch in channels:
        model = db.query(Model).filter_by(id=ch.model_id).first()
        station = db.query(Station).filter_by(id=ch.station_id).first()
        result.append(LineStationChannelWithNamesOut(
            id=ch.id,
            model_id=ch.model_id,
            line_category=ch.line_category,
            station_id=ch.station_id,
            channel_count=ch.channel_count,
            model_code=model.model_code if model else None,
            model_name=model.model_name if model else None,
            station_code=station.station_code if station else None,
            station_name=station.station_name if station else None,
        ))
    return result


@app.put("/line-station-channels/{channel_id}", response_model=LineStationChannelOut, tags=["通道"])
def update_line_station_channel(
    channel_id: uuid.UUID,
    data: LineStationChannelUpdate,
    db: Session = Depends(get_db),
):
    ch = db.query(LineStationChannel).filter_by(id=channel_id).first()
    if not ch:
        raise HTTPException(404, "通道记录不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(ch, key, value)
    db.commit()
    db.refresh(ch)
    return ch


@app.delete("/line-station-channels/{channel_id}", tags=["通道"])
def delete_line_station_channel(channel_id: uuid.UUID, db: Session = Depends(get_db)):
    ch = db.query(LineStationChannel).filter_by(id=channel_id).first()
    if not ch:
        raise HTTPException(404, "通道记录不存在")
    db.delete(ch)
    db.commit()
    return {"status": "ok"}


@app.get("/channels/grouped", tags=["通道"])
def get_channels_grouped(db: Session = Depends(get_db)):
    """按机种→机种类型→站别分组展示通道配置"""
    channels = db.query(LineStationChannel).all()
    models = db.query(Model).all()
    stations = db.query(Station).all()

    model_map = {m.id: m for m in models}
    station_map = {s.id: s for s in stations}

    cat_labels = {"auto": "自动线", "low_speed": "低速线", "high_speed": "高速线", "manual": "手动线"}

    # Group by model -> line_category -> station
    grouped = {}
    for ch in channels:
        model = model_map.get(ch.model_id)
        model_code = model.model_code if model else "未关联机种"
        station = station_map.get(ch.station_id)
        station_name = station.station_name if station else "未知站别"
        cat_label = cat_labels.get(ch.line_category, ch.line_category)

        if model_code not in grouped:
            grouped[model_code] = {}
        cat_key = ch.line_category
        if cat_key not in grouped[model_code]:
            grouped[model_code][cat_key] = {
                "line_category": ch.line_category,
                "line_category_label": cat_label,
                "stations": {},
            }
        if station_name not in grouped[model_code][cat_key]["stations"]:
            grouped[model_code][cat_key]["stations"][station_name] = {
                "station_id": str(ch.station_id),
                "station_code": station.station_code if station else None,
                "channels": [],
            }
        grouped[model_code][cat_key]["stations"][station_name]["channels"].append({
            "id": str(ch.id),
            "channel_count": ch.channel_count,
        })

    return grouped
