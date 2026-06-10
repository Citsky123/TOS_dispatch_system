"""
派遣失败处理规则
呼叫失败判断标准：
  - 老鹰通过对讲机/电话连续呼叫3次，单次间隔1分钟，累计超5分钟仍无法联系
  - 联系直属主管，主管无法明确该人员位置与在岗状态
顺延规则：自动顺延至下一位，重试次数不超过3次
失败影响：产生必应到工作台，写原因，直属领导审批
"""
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from uuid import UUID
from sqlalchemy.orm import Session

from models.tables import (
    Personnel, WorkOrder, DispatchLog, CallRecord,
    SystemConfig,
)
from .dispatch import DispatchEngine
from .exclusion import ExclusionEngine


class FailureHandler:
    """派遣失败处理器"""

    def __init__(self, db: Session):
        self.db = db
        self.dispatch = DispatchEngine(db)
        self.exclusion = ExclusionEngine(db)

    def _get_config_int(self, key: str, default: int = 0) -> int:
        cfg = self.db.query(SystemConfig).filter_by(config_key=key).first()
        return int(cfg.config_value) if cfg else default

    def record_call(
        self,
        dispatch_log_id: UUID,
        method: str,
        result: str,
        duration_sec: Optional[int] = None,
    ) -> CallRecord:
        """
        记录一次呼叫
        method: radio / phone
        result: success / no_answer / failed
        """
        record = CallRecord(
            dispatch_log_id=dispatch_log_id,
            call_method=method,
            call_result=result,
            duration_sec=duration_sec,
        )
        self.db.add(record)

        # 更新派遣记录的呼叫次数
        log = self.db.query(DispatchLog).filter_by(id=dispatch_log_id).first()
        if log:
            log.call_count = (log.call_count or 0) + 1

        self.db.commit()
        self.db.refresh(record)
        return record

    def check_call_failed(self, dispatch_log_id: UUID) -> bool:
        """
        判断是否呼叫失败：
        连续3次呼叫，单次间隔1分钟，累计超5分钟仍无法联系
        """
        max_attempts = self._get_config_int("call_max_attempts", 3)
        total_timeout = self._get_config_int("call_total_timeout_min", 5)

        log = self.db.query(DispatchLog).filter_by(id=dispatch_log_id).first()
        if not log:
            return False

        calls = (
            self.db.query(CallRecord)
            .filter(CallRecord.dispatch_log_id == dispatch_log_id)
            .order_by(CallRecord.call_time)
            .all()
        )

        if len(calls) < max_attempts:
            return False

        # 检查是否都失败
        failed_calls = [c for c in calls if c.call_result != "success"]
        if len(failed_calls) < max_attempts:
            return False

        # 检查累计时间
        first_call = calls[0].call_time
        last_call = calls[-1].call_time
        elapsed = (last_call - first_call).total_seconds() / 60

        if elapsed >= total_timeout:
            log.call_failed = True
            log.failure_reason = f"连续{max_attempts}次呼叫失败，累计{elapsed:.1f}分钟"
            log.result = "failed"
            self.db.commit()
            return True

        return False

    def handle_failure(self, dispatch_log_id: UUID) -> Optional[DispatchLog]:
        """
        处理派遣失败：
        1. 标记当前派遣失败
        2. 自动顺延至下一位符合条件的人员
        3. 记录失败信息
        """
        log = self.db.query(DispatchLog).filter_by(id=dispatch_log_id).first()
        if not log:
            return None

        work_order = (
            self.db.query(WorkOrder)
            .filter_by(id=log.work_order_id)
            .first()
        )
        if not work_order:
            return None

        # 标记失败
        log.call_failed = True
        log.result = "failed"

        # 记录失败影响到工作台（这里用print模拟）
        self._create_failure_work_item(log)

        # 顺延到下一位
        next_log = self._dispatch_next(work_order, log)
        self.db.commit()
        return next_log

    def _dispatch_next(
        self,
        work_order: WorkOrder,
        failed_log: DispatchLog,
    ) -> Optional[DispatchLog]:
        """
        顺延至下一位符合条件的人员
        """
        eligible = self.exclusion.get_eligible_personnel(work_order)
        # 排除已经尝试过的人员
        tried_ids = self._get_tried_personnel(work_order.id)
        eligible = [pid for pid in eligible if pid not in tried_ids]

        if not eligible:
            return None

        # 获取派遣链
        from .dispatch import DispatchEngine
        chain = DispatchEngine.ALERT_DISPATCH_CHAINS.get(work_order.order_type, [])
        is_npi = self.dispatch._is_npi_line(work_order.line_id)
        candidates = self.dispatch._build_candidates(work_order, chain, eligible, is_npi)

        if not candidates:
            return None

        chosen = candidates[0]
        new_log = DispatchLog(
            work_order_id=work_order.id,
            personnel_id=chosen,
            dispatch_type="auto",
            dispatch_round=(failed_log.dispatch_round or 1) + 1,
        )
        self.db.add(new_log)

        work_order.assigned_to = chosen
        work_order.status = "dispatched"
        self.db.commit()
        self.db.refresh(new_log)
        return new_log

    def _get_tried_personnel(self, work_order_id: UUID) -> set:
        """获取已尝试过的人员ID集合"""
        logs = (
            self.db.query(DispatchLog)
            .filter(DispatchLog.work_order_id == work_order_id)
            .all()
        )
        return {log.personnel_id for log in logs}

    def _create_failure_work_item(self, dispatch_log: DispatchLog):
        """
        产生必应到工作台的记录
        需要写原因，直属领导审批
        """
        personnel = (
            self.db.query(Personnel)
            .filter_by(id=dispatch_log.personnel_id)
            .first()
        )
        print(
            f"[WORK_ITEM] 派遣失败通知 - "
            f"工单: {dispatch_log.work_order_id}, "
            f"人员: {personnel.name if personnel else dispatch_log.personnel_id}, "
            f"原因: {dispatch_log.failure_reason}, "
            f"需直属领导审批"
        )

    def get_failure_history(self, work_order_id: UUID) -> List[Dict]:
        """获取工单的失败历史"""
        logs = (
            self.db.query(DispatchLog)
            .filter(
                DispatchLog.work_order_id == work_order_id,
                DispatchLog.call_failed == True,
            )
            .order_by(DispatchLog.dispatched_at)
            .all()
        )
        return [
            {
                "dispatch_log_id": str(log.id),
                "personnel_id": str(log.personnel_id),
                "dispatch_round": log.dispatch_round,
                "failure_reason": log.failure_reason,
                "dispatched_at": log.dispatched_at.isoformat(),
            }
            for log in logs
        ]
