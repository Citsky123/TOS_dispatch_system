"""
兜底派遣与告警规则
无人可派遣时的处理逻辑：
1. 释放前置排除池人员（按优先级：自主工单→就餐时间→不可派遣→老鹰替岗）
2. 自主工单超40分钟自动解除
3. 解除后仅用于本次兜底派遣，完成后自动恢复
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple
from uuid import UUID
from sqlalchemy.orm import Session

from models.tables import (
    Personnel, PersonnelStatus, WorkOrder, DispatchLog,
    FallbackDispatchLog, SystemConfig, MealTime,
)
from .exclusion import ExclusionEngine
from .dispatch import DispatchEngine


# 解除优先级顺序
RELEASE_PRIORITY = [
    "auto_work_order_timeout",   # 自主工单超40分钟
    "meal_time",                 # 就餐时间人员
    "not_dispatchable",          # 不可派遣人员
    "eagle_replace",             # 老鹰替岗人员
]


class FallbackEngine:
    """兜底派遣引擎"""

    def __init__(self, db: Session):
        self.db = db
        self.exclusion = ExclusionEngine(db)
        self.dispatch = DispatchEngine(db)

    def _get_config_int(self, key: str, default: int = 0) -> int:
        cfg = self.db.query(SystemConfig).filter_by(config_key=key).first()
        return int(cfg.config_value) if cfg else default

    def attempt_fallback(self, work_order: WorkOrder) -> Optional[DispatchLog]:
        """
        尝试兜底派遣：
        1. 先尝试正常派遣
        2. 无人时按优先级释放排除池人员
        3. 记录兜底日志
        """
        # 先尝试正常派遣
        result = self.dispatch.auto_dispatch(work_order)
        if result:
            return result

        # 获取排除池
        excluded = self.exclusion.get_all_excluded(work_order)
        all_excluded_ids = set()
        for ids in excluded.values():
            all_excluded_ids.update(ids)

        if not all_excluded_ids:
            # 完全无人可用，触发告警
            self._trigger_alert(work_order)
            return None

        # 按优先级释放
        released = self._release_by_priority(excluded, work_order)
        if not released:
            self._trigger_alert(work_order)
            return None

        # 用释放的人员尝试派遣
        result = self.dispatch.auto_dispatch(work_order)

        # 记录兜底日志
        self._log_fallback(work_order, all_excluded_ids, released)

        return result

    def auto_release_timeout_work_orders(self) -> List[Dict]:
        """
        自动解除超时的自主工单（超40分钟自动解除）
        返回被解除的人员信息
        """
        timeout_min = self._get_config_int("auto_work_order_timeout_min", 40)
        cutoff = datetime.now() - timedelta(minutes=timeout_min)

        # 查找超时的自主工单
        timeout_orders = (
            self.db.query(WorkOrder)
            .filter(
                WorkOrder.order_type == "manual_auto",
                WorkOrder.status.notin_(["closed", "rejected"]),
                WorkOrder.created_at < cutoff,
                WorkOrder.assigned_to.isnot(None),
            )
            .all()
        )

        released = []
        for order in timeout_orders:
            personnel_id = order.assigned_to
            if not personnel_id:
                continue

            # 释放该人员
            status = (
                self.db.query(PersonnelStatus)
                .filter_by(personnel_id=personnel_id)
                .first()
            )
            if status and status.status == "on_dispatch":
                status.status = "idle"
                status.current_work_order_id = None
                released.append({
                    "personnel_id": str(personnel_id),
                    "work_order_id": str(order.id),
                    "order_no": order.order_no,
                })

            # 设置为不可派遣人员（有效时间8H）
            not_disp_hours = self._get_config_int("not_dispatchable_duration_hours", 8)
            self.exclusion.set_not_dispatchable(personnel_id, hours=not_disp_hours)

        if released:
            self.db.commit()

        return released

    def _release_by_priority(
        self,
        excluded: Dict[str, List[UUID]],
        work_order: WorkOrder,
    ) -> Optional[Tuple[UUID, str]]:
        """
        按优先级释放排除池人员
        返回: (被释放人员ID, 释放原因)
        """
        release_order = [
            ("auto_work_order_timeout", self._release_auto_work_order),
            ("meal_time",              self._release_meal_time),
            ("not_dispatchable",       self._release_not_dispatchable),
            ("eagle_replace",          self._release_eagle_replace),
        ]

        for reason, release_fn in release_order:
            candidates = excluded.get(reason, [])
            if not candidates:
                continue

            released_id = release_fn(candidates)
            if released_id:
                return (released_id, reason)

        return None

    def _release_auto_work_order(self, candidate_ids: List[UUID]) -> Optional[UUID]:
        """释放自主工单超时人员"""
        timeout_min = self._get_config_int("auto_work_order_timeout_min", 40)
        cutoff = datetime.now() - timedelta(minutes=timeout_min)

        for pid in candidate_ids:
            status = (
                self.db.query(PersonnelStatus)
                .filter_by(personnel_id=pid)
                .first()
            )
            if not status or not status.current_work_order_id:
                continue

            order = (
                self.db.query(WorkOrder)
                .filter_by(id=status.current_work_order_id)
                .first()
            )
            if order and order.order_type == "manual_auto" and order.created_at < cutoff:
                # 释放该人员
                status.status = "idle"
                status.current_work_order_id = None
                self.db.commit()
                return pid
        return None

    def _release_meal_time(self, candidate_ids: List[UUID]) -> Optional[UUID]:
        """
        释放就餐时间人员：
        优先释放就餐时段即将结束（5分钟内）的人员
        """
        now = datetime.now()
        current_time = now.time()

        # 查找就餐时段即将结束的人员（优先释放）
        best_candidate = None
        best_remaining = None

        for pid in candidate_ids:
            mt = self.db.query(MealTime).filter_by(personnel_id=pid).first()
            if not mt:
                # 没有meal_times记录，使用默认行为
                if best_candidate is None:
                    best_candidate = pid
                continue

            # 检查各时段的结束时间
            end_times = [
                mt.day_lunch_end, mt.day_dinner_end,
                mt.night_lunch_end, mt.night_dinner_end,
            ]
            for end_t in end_times:
                if end_t is None:
                    continue
                # 计算距离就餐结束还有多少分钟
                remaining = self._minutes_until(current_time, end_t)
                if remaining is not None and remaining <= 5:
                    if best_remaining is None or remaining < best_remaining:
                        best_candidate = pid
                        best_remaining = remaining

        # 如果没有即将结束的，选第一个
        if best_candidate is None and candidate_ids:
            best_candidate = candidate_ids[0]

        if best_candidate:
            status = (
                self.db.query(PersonnelStatus)
                .filter_by(personnel_id=best_candidate)
                .first()
            )
            if status:
                status.status = "idle"
                self.db.commit()
            return best_candidate
        return None

    @staticmethod
    def _minutes_until(current, target) -> int:
        """计算从current到target还有多少分钟（支持跨午夜）"""
        from datetime import time as time_type
        if not isinstance(target, time_type):
            return None
        # 转换为当天分钟数
        c_min = current.hour * 60 + current.minute
        t_min = target.hour * 60 + target.minute
        diff = t_min - c_min
        if diff < -720:  # 跨午夜
            diff += 1440
        return diff if diff >= 0 else None

    def check_meal_rotation_alert(self) -> List[Dict]:
        """
        检查就餐轮岗预警：
        当多名人员在同一就餐时段，需要轮岗吃饭时，
        提前 alert_min 分钟发出预警（可挂自主预警工单）
        逻辑：同一就餐时段内，如果所有人都正在出警/不可派遣，
        需要发出轮岗预警
        """
        alert_min = self._get_config_int("meal_rotation_alert_min", 15)
        now = datetime.now()
        current_time = now.time()

        meal_records = self.db.query(MealTime).filter(MealTime.is_exempt == False).all()
        alerts = []

        for mt in meal_records:
            # 检查每个就餐时段，判断距离开始时间是否在预警范围内
            slots = [
                ("day_lunch", mt.day_lunch_start, mt.day_lunch_end),
                ("day_dinner", mt.day_dinner_start, mt.day_dinner_end),
                ("night_lunch", mt.night_lunch_start, mt.night_lunch_end),
                ("night_dinner", mt.night_dinner_start, mt.night_dinner_end),
            ]
            for slot_name, start, end in slots:
                if start is None or end is None:
                    continue
                remaining = self._minutes_until(current_time, start)
                if remaining is not None and 0 < remaining <= alert_min:
                    # 该人员即将进入就餐时段
                    status = (
                        self.db.query(PersonnelStatus)
                        .filter_by(personnel_id=mt.personnel_id)
                        .first()
                    )
                    if status and status.status in ("on_dispatch", "eagle_replace"):
                        personnel = self.db.query(Personnel).filter_by(id=mt.personnel_id).first()
                        alerts.append({
                            "personnel_id": str(mt.personnel_id),
                            "personnel_name": personnel.name if personnel else "未知",
                            "slot": slot_name,
                            "meal_start": str(start),
                            "meal_end": str(end),
                            "minutes_until_meal": remaining,
                            "current_status": status.status,
                            "suggestion": "可挂自主预警（工作需求需轮岗吃饭）",
                        })

        return alerts

    def _release_not_dispatchable(self, candidate_ids: List[UUID]) -> Optional[UUID]:
        """释放不可派遣人员（优先各lead）"""
        # 先找lead
        leads = (
            self.db.query(Personnel)
            .filter(
                Personnel.id.in_(candidate_ids),
                Personnel.job_id == "Lead",
            )
            .all()
        )
        targets = [l.id for l in leads] if leads else candidate_ids

        if targets:
            pid = targets[0]
            status = (
                self.db.query(PersonnelStatus)
                .filter_by(personnel_id=pid)
                .first()
            )
            if status:
                status.status = "idle"
                status.not_dispatchable_until = None
                self.db.commit()
            return pid
        return None

    def _release_eagle_replace(self, candidate_ids: List[UUID]) -> Optional[UUID]:
        """释放老鹰替岗人员"""
        if candidate_ids:
            pid = candidate_ids[0]
            status = (
                self.db.query(PersonnelStatus)
                .filter_by(personnel_id=pid)
                .first()
            )
            if status:
                status.status = "idle"
                self.db.commit()
            return pid
        return None

    def _log_fallback(
        self,
        work_order: WorkOrder,
        all_excluded: set,
        released: Tuple[UUID, str],
    ):
        """记录兜底派遣日志"""
        log = FallbackDispatchLog(
            work_order_id=work_order.id,
            original_excluded=list(all_excluded),
            released_personnel_id=released[0],
            release_reason=released[1],
        )
        self.db.add(log)
        self.db.commit()

    def restore_fallback_personnel(self, work_order_id: UUID):
        """
        恢复兜底派遣人员的原排除状态
        派遣完成后自动恢复
        """
        logs = (
            self.db.query(FallbackDispatchLog)
            .filter(
                FallbackDispatchLog.work_order_id == work_order_id,
                FallbackDispatchLog.is_restored == False,
            )
            .all()
        )

        for log in logs:
            status = (
                self.db.query(PersonnelStatus)
                .filter_by(personnel_id=log.released_personnel_id)
                .first()
            )
            if status:
                # 恢复到对应的排除状态
                if log.release_reason == "eagle_replace":
                    status.status = "eagle_replace"
                elif log.release_reason == "not_dispatchable":
                    status.status = "not_dispatchable"
                elif log.release_reason == "meal_time":
                    status.status = "meal"

            log.is_restored = True
            log.restored_at = datetime.now()

        self.db.commit()

    def _trigger_alert(self, work_order: WorkOrder):
        """
        无人派遣告警：老鹰电话汇报给各lead或者老板
        实际实现中可对接通知系统
        """
        print(f"[ALERT] 无人可派遣！工单: {work_order.order_no}, 需老鹰电话汇报给Lead/老板")
