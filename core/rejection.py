"""
拒单规则
允许拒单：自主、终端、特殊、保养
禁止拒单：一级、二级、OBA、OQC
拒单后工单回流规则 / 多次拒单升级规则
"""
from datetime import datetime, timedelta
from typing import Optional, Dict
from uuid import UUID
from sqlalchemy.orm import Session

from models.tables import (
    WorkOrder, RejectionRecord, DispatchLog, PersonnelLine,
    ProductionLine, SystemConfig,
)


# 允许拒单的工单类型
REJECTABLE_TYPES = {"self_service", "terminal", "special", "maintenance"}

# 禁止拒单的工单类型
NON_REJECTABLE_TYPES = {"primary", "secondary", "oba", "oqc"}


class RejectionEngine:
    """拒单引擎"""

    def __init__(self, db: Session):
        self.db = db

    def _get_config_int(self, key: str, default: int = 0) -> int:
        cfg = self.db.query(SystemConfig).filter_by(config_key=key).first()
        return int(cfg.config_value) if cfg else default

    def can_reject(self, work_order: WorkOrder) -> bool:
        """判断工单是否允许拒单"""
        return work_order.order_type not in NON_REJECTABLE_TYPES

    def reject_by_personnel(
        self,
        work_order: WorkOrder,
        personnel_id: UUID,
        reason: str,
        noted_personnel: Optional[UUID] = None,
    ) -> RejectionRecord:
        """
        出警人员申请拒单
        条件：
        1. 该人员正在线上处理但无法派遣到
        2. 当下无法复现但偶尔出现，需工程师挂自主主动观察
        """
        if not self.can_reject(work_order):
            raise ValueError(f"工单类型 {work_order.order_type} 不允许拒单")

        record = RejectionRecord(
            work_order_id=work_order.id,
            personnel_id=personnel_id,
            rejected_by=personnel_id,
            reject_type="personnel_apply",
            reject_reason=reason,
        )

        # 检查是否需要升级（同线2次拒单）
        if noted_personnel:
            record.reject_reason += f" | 备注出警人员: {noted_personnel}"

        escalation = self._check_escalation(work_order)
        record.escalation_required = escalation

        self.db.add(record)
        self._handle_rejection_flow(work_order)
        self.db.commit()
        self.db.refresh(record)
        return record

    def reject_by_eagle(
        self,
        work_order: WorkOrder,
        eagle_id: UUID,
        reason: str,
        noted_personnel: Optional[UUID] = None,
    ) -> RejectionRecord:
        """
        老鹰主动拒单
        条件：
        1. 特殊预警（焊点检查）：老鹰根据后台数据/图片发现并无异常
        2. 当前出警人力不足，需调配附近正在出警人员
        """
        if not self.can_reject(work_order):
            raise ValueError(f"工单类型 {work_order.order_type} 不允许拒单")

        record = RejectionRecord(
            work_order_id=work_order.id,
            personnel_id=work_order.assigned_to or eagle_id,
            rejected_by=eagle_id,
            reject_type="eagle_active",
            reject_reason=reason,
        )

        if noted_personnel:
            record.reject_reason += f" | 备注出警人员: {noted_personnel}"

        escalation = self._check_escalation(work_order)
        record.escalation_required = escalation

        self.db.add(record)
        self._handle_rejection_flow(work_order)
        self.db.commit()
        self.db.refresh(record)
        return record

    def _check_escalation(self, work_order: WorkOrder) -> bool:
        """
        多次拒单升级规则：同一条线2次拒单需派遣该机种负责人前往确认
        """
        threshold = self._get_config_int("rejection_escalation_count", 2)

        if not work_order.line_id:
            return False

        # 统计该线的拒单次数
        count = (
            self.db.query(RejectionRecord)
            .join(WorkOrder, RejectionRecord.work_order_id == WorkOrder.id)
            .filter(WorkOrder.line_id == work_order.line_id)
            .count()
        )
        return count >= threshold

    def _handle_rejection_flow(self, work_order: WorkOrder):
        """
        拒单后的工单回流规则：
        - 终端：拒单后显示拒单原因，汇报给产线
        - 特殊：拒单后1h内不得显示，未处理好1H后再显示
        - 一级：不得拒单（已在can_reject中拦截）
        """
        if work_order.order_type == "terminal":
            # 终端：标记为待重新派遣
            work_order.status = "pending"
            work_order.assigned_to = None

        elif work_order.order_type == "special":
            # 特殊：1小时内不显示
            work_order.status = "rejected"
            # 实际系统中应设置定时器，1小时后重新激活

        elif work_order.order_type in ("manual_auto", "maintenance"):
            work_order.status = "pending"
            work_order.assigned_to = None

    def get_escalation_target(self, work_order: WorkOrder) -> Optional[UUID]:
        """
        获取升级派遣目标：该机种负责人
        """
        if not work_order.line_id:
            return None

        link = (
            self.db.query(PersonnelLine)
            .filter(
                PersonnelLine.line_id == work_order.line_id,
                PersonnelLine.role_on_line == "owner",
            )
            .first()
        )
        return link.personnel_id if link else None

    def get_rejection_history(self, work_order_id: UUID):
        """获取工单拒单历史"""
        return (
            self.db.query(RejectionRecord)
            .filter(RejectionRecord.work_order_id == work_order_id)
            .order_by(RejectionRecord.rejected_at.desc())
            .all()
        )
