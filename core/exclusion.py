"""
前置排除池 - 全场景通用人员筛选规则
固定排除项：老鹰替岗人员、正在出警人员、不可派遣人员、就餐时段人员、未出勤人员
"""
from datetime import datetime, time, timedelta
from typing import List, Dict, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from models.tables import (
    Personnel, PersonnelStatus, WorkOrder, AttendanceSwipe,
    PersonnelLine, ProductionLine, SystemConfig, MealTime,
)


class ExclusionEngine:
    """前置排除池引擎"""

    def __init__(self, db: Session):
        self.db = db
        self._config_cache: Dict[str, str] = {}

    def _get_config(self, key: str) -> str:
        if key not in self._config_cache:
            cfg = self.db.query(SystemConfig).filter_by(config_key=key).first()
            self._config_cache[key] = cfg.config_value if cfg else ""
        return self._config_cache[key]

    def get_all_excluded(
        self,
        work_order: Optional[WorkOrder] = None,
        exclude_override: bool = False,
    ) -> Dict[str, List[UUID]]:
        """
        获取所有被排除的人员，按排除原因分类返回。
        返回: {排除原因: [人员ID列表]}
        """
        result: Dict[str, List[UUID]] = {
            "eagle_replace": [],
            "on_dispatch": [],
            "not_dispatchable": [],
            "meal_time": [],
            "not_attended": [],
        }

        all_personnel = (
            self.db.query(Personnel)
            .filter(Personnel.status == 1)
            .all()
        )
        active_ids = {p.id for p in all_personnel}

        # 1. 老鹰替岗人员
        result["eagle_replace"] = self._filter_eagle_replace(active_ids)

        # 2. 正在出警人员（含自主工单）
        result["on_dispatch"] = self._filter_on_dispatch(active_ids)

        # 3. 不可派遣人员
        result["not_dispatchable"] = self._filter_not_dispatchable(active_ids)

        # 4. 就餐时段人员
        result["meal_time"] = self._filter_meal_time(active_ids)

        # 5. 未出勤人员
        result["not_attended"] = self._filter_not_attended(active_ids)

        return result

    def get_eligible_personnel(
        self,
        work_order: Optional[WorkOrder] = None,
    ) -> List[UUID]:
        """
        获取可派遣人员列表（排除所有被排除项后的人员）
        """
        excluded = self.get_all_excluded(work_order)
        all_excluded_ids = set()
        for ids in excluded.values():
            all_excluded_ids.update(ids)

        all_personnel = (
            self.db.query(Personnel)
            .filter(Personnel.status == 1)
            .all()
        )
        return [p.id for p in all_personnel if p.id not in all_excluded_ids]

    def _filter_eagle_replace(self, active_ids: set) -> List[UUID]:
        """
        老鹰替岗人员：
        1. 状态=老鹰替岗中
        2. 可替老鹰岗人员
        """
        statuses = (
            self.db.query(PersonnelStatus)
            .filter(
                PersonnelStatus.personnel_id.in_(active_ids),
                PersonnelStatus.status == "eagle_replace",
            )
            .all()
        )
        return [s.personnel_id for s in statuses]

    def _filter_on_dispatch(self, active_ids: set) -> List[UUID]:
        """
        正在出警人员：工单未结案（包含自主工单）
        """
        open_orders = (
            self.db.query(WorkOrder)
            .filter(
                WorkOrder.assigned_to.isnot(None),
                WorkOrder.status.notin_(["closed", "rejected"]),
            )
            .all()
        )
        dispatched_ids = {o.assigned_to for o in open_orders}
        return [pid for pid in dispatched_ids if pid in active_ids]

    def _filter_not_dispatchable(self, active_ids: set) -> List[UUID]:
        """
        不可派遣人员：not_dispatchable_until 未过期
        """
        now = datetime.now()
        statuses = (
            self.db.query(PersonnelStatus)
            .filter(
                PersonnelStatus.personnel_id.in_(active_ids),
                PersonnelStatus.status == "not_dispatchable",
                PersonnelStatus.not_dispatchable_until > now,
            )
            .all()
        )
        return [s.personnel_id for s in statuses]

    def _filter_meal_time(self, active_ids: set) -> List[UUID]:
        """
        就餐时段人员：根据 meal_times 表判断当前是否在就餐时段
        自动根据当前时间判断白班/夜班，并检查对应时段
        跨午夜时间段（如23:00~00:00）也能正确处理
        is_exempt=True 的人员永远不排除（免就餐）
        """
        now = datetime.now()
        current_time = now.time()

        meal_records = (
            self.db.query(MealTime)
            .filter(MealTime.personnel_id.in_(active_ids))
            .all()
        )

        meal_ids = []
        for mt in meal_records:
            if mt.is_exempt:
                continue
            if self._is_in_meal_slot(mt, current_time):
                meal_ids.append(mt.personnel_id)

        return meal_ids

    def is_personnel_in_meal_time(self, personnel_id) -> bool:
        """检查指定人员当前是否在就餐时段"""
        now = datetime.now()
        current_time = now.time()
        mt = self.db.query(MealTime).filter_by(personnel_id=personnel_id).first()
        if not mt or mt.is_exempt:
            return False
        return self._is_in_meal_slot(mt, current_time)

    def _is_in_meal_slot(self, mt, current_time: time) -> bool:
        """判断当前时间是否落在该人员的任一就餐时段内"""
        # 根据 shift_type 决定检查哪些时段
        # 实际上每人都可能需要白班+夜班的时段，所以全部检查
        slots = [
            (mt.day_lunch_start, mt.day_lunch_end),
            (mt.day_dinner_start, mt.day_dinner_end),
            (mt.night_lunch_start, mt.night_lunch_end),
            (mt.night_dinner_start, mt.night_dinner_end),
        ]
        for start, end in slots:
            if start is None or end is None:
                continue
            if self._time_in_range(current_time, start, end):
                return True
        return False

    @staticmethod
    def _time_in_range(current: time, start: time, end: time) -> bool:
        """判断 current 是否在 [start, end] 范围内，支持跨午夜"""
        if start <= end:
            return start <= current <= end
        else:
            # 跨午夜，如 23:00 ~ 00:00
            return current >= start or current <= end

    def _filter_not_attended(self, active_ids: set) -> List[UUID]:
        """
        未出勤人员：当日进厂三辊闸无刷卡记录
        """
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        swiped_today = (
            self.db.query(AttendanceSwipe.personnel_id)
            .filter(
                AttendanceSwipe.personnel_id.in_(active_ids),
                AttendanceSwipe.swipe_time >= today_start,
                AttendanceSwipe.direction == "in",
            )
            .distinct()
            .all()
        )
        swiped_ids = {row[0] for row in swiped_today}
        return [pid for pid in active_ids if pid not in swiped_ids]

    def set_not_dispatchable(self, personnel_id: UUID, hours: int = 8):
        """设置人员为不可派遣状态"""
        status = (
            self.db.query(PersonnelStatus)
            .filter_by(personnel_id=personnel_id)
            .first()
        )
        if status:
            status.status = "not_dispatchable"
            status.not_dispatchable_until = datetime.now() + timedelta(hours=hours)
            self.db.commit()
