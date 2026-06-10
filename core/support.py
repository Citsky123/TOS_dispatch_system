"""
支援派遣规则体系
触发条件：处理超时30分钟 / 处理人主动要求支援
派遣链：该机种负责人 → 其他产品工程师 → Lead
结案：支援人员回复结案
"""
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from uuid import UUID
from sqlalchemy.orm import Session

from models.tables import (
    Personnel, PersonnelStatus, PersonnelLine, ProductionLine,
    WorkOrder, SupportRecord, DispatchLog, SystemConfig,
)
from .exclusion import ExclusionEngine
from .dispatch import DispatchEngine


class SupportEngine:
    """支援派遣引擎"""

    def __init__(self, db: Session):
        self.db = db
        self.exclusion = ExclusionEngine(db)
        self.dispatch = DispatchEngine(db)

    def _get_config_int(self, key: str, default: int = 0) -> int:
        cfg = self.db.query(SystemConfig).filter_by(config_key=key).first()
        return int(cfg.config_value) if cfg else default

    def request_support(
        self,
        work_order: WorkOrder,
        requester_id: UUID,
        reason: str,
    ) -> SupportRecord:
        """
        申请支援
        触发条件：处理超时30分钟 / 处理人主动要求
        """
        record = SupportRecord(
            work_order_id=work_order.id,
            requester_id=requester_id,
            support_reason=reason,
            status="pending",
        )
        self.db.add(record)

        work_order.status = "support_needed"
        self.db.commit()
        self.db.refresh(record)
        return record

    def auto_check_support_needed(self) -> List[Dict]:
        """
        自动检查需要支援的工单：处理超时30分钟
        返回需要支援的工单信息
        """
        timeout_min = self._get_config_int("support_trigger_timeout_min", 30)
        cutoff = datetime.now() - timedelta(minutes=timeout_min)

        # 查找处理中超时的工单
        timeout_orders = (
            self.db.query(WorkOrder)
            .filter(
                WorkOrder.status == "processing",
                WorkOrder.assigned_to.isnot(None),
                WorkOrder.updated_at < cutoff,
            )
            .all()
        )

        result = []
        for order in timeout_orders:
            # 检查是否已有支援记录
            existing = (
                self.db.query(SupportRecord)
                .filter(
                    SupportRecord.work_order_id == order.id,
                    SupportRecord.status != "completed",
                )
                .first()
            )
            if existing:
                continue

            result.append({
                "work_order_id": str(order.id),
                "order_no": order.order_no,
                "assigned_to": str(order.assigned_to),
                "processing_time_min": (
                    (datetime.now() - order.updated_at).total_seconds() / 60
                ),
            })

        return result

    def dispatch_support(self, support_record: SupportRecord) -> Optional[DispatchLog]:
        """
        派遣支援人员
        链：该机种负责人 → 其他产品工程师 → Lead
        """
        work_order = (
            self.db.query(WorkOrder)
            .filter_by(id=support_record.work_order_id)
            .first()
        )
        if not work_order:
            return None

        eligible = self.exclusion.get_eligible_personnel(work_order)
        # 排除当前处理人
        if work_order.assigned_to:
            eligible = [pid for pid in eligible if pid != work_order.assigned_to]

        if not eligible:
            return None

        # 按支援链找人
        candidates = self._build_support_chain(work_order, eligible)
        if not candidates:
            return None

        chosen = candidates[0]
        support_record.support_personnel_id = chosen
        support_record.status = "assigned"

        # 创建派遣记录
        log = DispatchLog(
            work_order_id=work_order.id,
            personnel_id=chosen,
            dispatch_type="support",
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def complete_support(self, support_record_id: UUID, personnel_id: UUID):
        """
        支援人员回复结案
        """
        record = (
            self.db.query(SupportRecord)
            .filter_by(id=support_record_id)
            .first()
        )
        if not record:
            raise ValueError("支援记录不存在")

        record.status = "completed"
        record.completed_at = datetime.now()

        # 更新工单状态
        work_order = (
            self.db.query(WorkOrder)
            .filter_by(id=record.work_order_id)
            .first()
        )
        if work_order:
            work_order.status = "closed"
            work_order.closed_at = datetime.now()
            work_order.close_reason = f"支援结案 - 支援人: {personnel_id}"

        self.db.commit()

    def _build_support_chain(
        self,
        work_order: WorkOrder,
        eligible: List[UUID],
    ) -> List[UUID]:
        """构建支援派遣链"""
        candidates = []
        seen = set()

        # 1. 该机种负责人
        if work_order.line_id:
            owners = (
                self.db.query(PersonnelLine)
                .filter(
                    PersonnelLine.line_id == work_order.line_id,
                    PersonnelLine.role_on_line == "owner",
                )
                .all()
            )
            for o in owners:
                if o.personnel_id in eligible and o.personnel_id not in seen:
                    candidates.append(o.personnel_id)
                    seen.add(o.personnel_id)

        # 2. 其他产品工程师
        engineers = (
            self.db.query(Personnel)
            .filter(
                Personnel.id.in_(eligible),
                Personnel.job_id == "产品工程师",
            )
            .all()
        )
        for e in engineers:
            if e.id not in seen:
                candidates.append(e.id)
                seen.add(e.id)

        # 3. Lead
        leads = (
            self.db.query(Personnel)
            .filter(
                Personnel.id.in_(eligible),
                Personnel.job_id == "Lead",
            )
            .all()
        )
        for l in leads:
            if l.id not in seen:
                candidates.append(l.id)
                seen.add(l.id)

        return candidates
