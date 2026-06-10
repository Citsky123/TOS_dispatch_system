"""
派遣引擎 - 自动派遣规则 + 手动派遣规则
NPI线体专属规则 / 量产机种通用规则
"""
from datetime import datetime
from typing import List, Optional, Dict
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func as sql_func

from models.tables import (
    Personnel, PersonnelStatus, PersonnelLine, PersonnelArea,
    ProductionLine, Station, Area, AreaSDU, WorkOrder, DispatchLog, SystemConfig,
    Model, PersonnelModel,
)
from .exclusion import ExclusionEngine


class DispatchEngine:
    """派遣引擎"""

    # 警报类型 → 派遣链（按优先级排列的角色标签）
    ALERT_DISPATCH_CHAINS: Dict[str, List[str]] = {
        "terminal":   ["area_sdu", "nearby_sdu", "model_owner", "other_engineer"],
        "primary":    ["model_owner", "other_engineer"],
        "special":    ["area_sdu", "nearby_sdu", "model_owner", "other_engineer"],
        "oba":        ["model_owner", "other_engineer"],
        "maintenance":["area_sdu", "wait_sdu"],
    }

    def __init__(self, db: Session):
        self.db = db
        self.exclusion = ExclusionEngine(db)

    def auto_dispatch(self, work_order: WorkOrder) -> Optional[DispatchLog]:
        """
        自动派遣：根据工单类型执行对应派遣链
        """
        chain = self.ALERT_DISPATCH_CHAINS.get(work_order.order_type)
        if not chain:
            return None

        is_npi = self._is_npi_line(work_order.line_id)
        eligible = self.exclusion.get_eligible_personnel(work_order)

        if not eligible:
            return None

        candidates = self._build_candidates(work_order, chain, eligible, is_npi)

        if not candidates:
            return None

        # 选第一个候选人派遣
        chosen = candidates[0]
        return self._create_dispatch_log(work_order, chosen, "auto")

    def manual_dispatch(self, work_order: WorkOrder, target_id: UUID) -> DispatchLog:
        """
        手动派遣：老鹰指定人员
        """
        return self._create_dispatch_log(work_order, target_id, "manual")

    def _is_npi_line(self, line_id: Optional[UUID]) -> bool:
        if not line_id:
            return False
        line = self.db.query(ProductionLine).filter_by(id=line_id).first()
        return line.is_npi if line else False

    def _build_candidates(
        self,
        work_order: WorkOrder,
        chain: List[str],
        eligible: List[UUID],
        is_npi: bool,
    ) -> List[UUID]:
        """
        按派遣链依次收集候选人，去重保序。
        NPI线体走NPI专属链，量产走通用链。
        """
        candidates: List[UUID] = []
        seen: set = set()

        if is_npi:
            npi_candidates = self._npi_chain(work_order, eligible)
            for pid in npi_candidates:
                if pid not in seen:
                    candidates.append(pid)
                    seen.add(pid)
            return candidates

        for role_tag in chain:
            ids = self._resolve_role(role_tag, work_order, eligible)
            for pid in ids:
                if pid not in seen:
                    candidates.append(pid)
                    seen.add(pid)
        return candidates

    def _npi_chain(self, work_order: WorkOrder, eligible: List[UUID]) -> List[UUID]:
        """
        NPI专属链：NPI机种负责人 → NPI代理人 → NPI团队
        同时查询 PersonnelLine 和 PersonnelModel 两个表
        """
        if not work_order.line_id:
            return []

        owner_ids: List[UUID] = []
        backup_ids: List[UUID] = []
        team_ids: List[UUID] = []
        seen: set = set()

        # 1. 从 PersonnelLine 表获取（direct-line roles）
        line_personnel = (
            self.db.query(PersonnelLine)
            .filter(PersonnelLine.line_id == work_order.line_id)
            .all()
        )
        for lp in line_personnel:
            if lp.personnel_id not in eligible:
                continue
            if lp.role_on_line == "npi_owner":
                if lp.personnel_id not in seen:
                    owner_ids.append(lp.personnel_id)
                    seen.add(lp.personnel_id)
            elif lp.role_on_line == "backup":
                if lp.personnel_id not in seen:
                    backup_ids.append(lp.personnel_id)
                    seen.add(lp.personnel_id)
            else:
                if lp.personnel_id not in seen:
                    team_ids.append(lp.personnel_id)
                    seen.add(lp.personnel_id)

        # 2. 从 PersonnelModel 表获取（管理端添加的机种负责人，role=owner）
        if work_order.model_id:
            model_owners = (
                self.db.query(PersonnelModel)
                .filter(
                    PersonnelModel.model_id == work_order.model_id,
                    PersonnelModel.role == "owner",
                )
                .all()
            )
            for mo in model_owners:
                if mo.personnel_id in eligible and mo.personnel_id not in seen:
                    owner_ids.append(mo.personnel_id)
                    seen.add(mo.personnel_id)
        else:
            # 兜底：通过线体找到其关联的 model_id
            line = self.db.query(ProductionLine).filter_by(id=work_order.line_id).first()
            if line and line.model_id:
                model_owners = (
                    self.db.query(PersonnelModel)
                    .filter(
                        PersonnelModel.model_id == line.model_id,
                        PersonnelModel.role == "owner",
                    )
                    .all()
                )
                for mo in model_owners:
                    if mo.personnel_id in eligible and mo.personnel_id not in seen:
                        owner_ids.append(mo.personnel_id)
                        seen.add(mo.personnel_id)

        return owner_ids + backup_ids + team_ids

    def _resolve_role(
        self,
        role_tag: str,
        work_order: WorkOrder,
        eligible: List[UUID],
    ) -> List[UUID]:
        """解析角色标签到人员ID列表"""

        if role_tag == "area_sdu":
            return self._get_area_sdu(work_order.area_id, eligible)

        if role_tag == "nearby_sdu":
            return self._get_nearby_sdu(work_order.area_id, eligible)

        if role_tag == "model_owner":
            return self._get_model_owners(work_order.line_id, work_order.model_id, eligible)

        if role_tag == "other_engineer":
            return self._get_other_engineers(eligible, work_order)

        if role_tag == "wait_sdu":
            return self._get_area_sdu(work_order.area_id, eligible)

        return []

    def _get_area_sdu(self, area_id: Optional[UUID], eligible: List[UUID]) -> List[UUID]:
        """获取区域SDU人员（PersonnelArea 手动关联 + AreaSDU 管理端设置）"""
        if not area_id:
            return []
        result = []

        # 1. 从 personnel_areas 手动关联表获取
        links = (
            self.db.query(PersonnelArea)
            .filter(PersonnelArea.area_id == area_id)
            .all()
        )
        for l in links:
            if l.personnel_id in eligible and l.personnel_id not in result:
                result.append(l.personnel_id)

        # 2. 从 area_sdus 管理端 SDU 设置获取（白班+夜班）
        sdus = (
            self.db.query(AreaSDU)
            .filter(AreaSDU.area_id == area_id)
            .all()
        )
        for sdu in sdus:
            if sdu.personnel_id in eligible and sdu.personnel_id not in result:
                result.append(sdu.personnel_id)

        return result

    def _get_nearby_sdu(self, area_id: Optional[UUID], eligible: List[UUID]) -> List[UUID]:
        """获取就近区域SDU（按忙闲率排序）"""
        if not area_id:
            return []

        area = self.db.query(Area).filter_by(id=area_id).first()
        if not area or not area.factory:
            return []

        # 同厂区下的其他区域
        sibling_areas = (
            self.db.query(Area)
            .filter(
                Area.factory == area.factory,
                Area.id != area_id,
            )
            .all()
        )

        nearby_ids: List[UUID] = []
        seen: set = set()
        for sibling in sibling_areas:
            # 1. personnel_areas 手动关联
            links = (
                self.db.query(PersonnelArea)
                .filter(PersonnelArea.area_id == sibling.id)
                .all()
            )
            for l in links:
                if l.personnel_id in eligible and l.personnel_id not in seen:
                    nearby_ids.append(l.personnel_id)
                    seen.add(l.personnel_id)

            # 2. area_sdus 管理端 SDU 设置
            sdus = (
                self.db.query(AreaSDU)
                .filter(AreaSDU.area_id == sibling.id)
                .all()
            )
            for sdu in sdus:
                if sdu.personnel_id in eligible and sdu.personnel_id not in seen:
                    nearby_ids.append(sdu.personnel_id)
                    seen.add(sdu.personnel_id)

        # 按忙闲率排序（idle优先）
        return self._sort_by_busy_rate(nearby_ids)

    def _get_model_owners(
        self,
        line_id: Optional[UUID],
        model_id: Optional[UUID],
        eligible: List[UUID],
    ) -> List[UUID]:
        """获取机种负责人"""
        # 优先通过 personnel_models 表按机种查找负责人
        if model_id:
            links = (
                self.db.query(PersonnelModel)
                .filter(
                    PersonnelModel.model_id == model_id,
                    PersonnelModel.role == "owner",
                )
                .all()
            )
            result = [l.personnel_id for l in links if l.personnel_id in eligible]
            if result:
                return result

        # 兜底：通过线体查找负责人（含 owner 和 npi_owner）
        if line_id:
            links = (
                self.db.query(PersonnelLine)
                .filter(
                    PersonnelLine.line_id == line_id,
                    PersonnelLine.role_on_line.in_(["owner", "npi_owner"]),
                )
                .all()
            )
            return [l.personnel_id for l in links if l.personnel_id in eligible]

        return []

    def _get_other_engineers(self, eligible: List[UUID], work_order: WorkOrder) -> List[UUID]:
        """获取其他产品工程师（排除已选）"""
        engineers = (
            self.db.query(Personnel)
            .filter(
                Personnel.id.in_(eligible),
                Personnel.job_id == "产品工程师",
            )
            .all()
        )
        return [e.id for e in engineers]

    def _sort_by_busy_rate(self, personnel_ids: List[UUID]) -> List[UUID]:
        """按忙闲率排序：idle排前面"""
        if not personnel_ids:
            return []

        statuses = (
            self.db.query(PersonnelStatus)
            .filter(PersonnelStatus.personnel_id.in_(personnel_ids))
            .all()
        )
        status_map = {s.personnel_id: s.status for s in statuses}

        idle = [pid for pid in personnel_ids if status_map.get(pid) == "idle"]
        busy = [pid for pid in personnel_ids if status_map.get(pid) != "idle"]
        return idle + busy

    def _create_dispatch_log(
        self,
        work_order: WorkOrder,
        personnel_id: UUID,
        dispatch_type: str,
    ) -> DispatchLog:
        """创建派遣记录并更新工单状态"""
        log = DispatchLog(
            work_order_id=work_order.id,
            personnel_id=personnel_id,
            dispatch_type=dispatch_type,
        )
        self.db.add(log)

        work_order.assigned_to = personnel_id
        work_order.status = "dispatched"

        # 更新人员状态
        status = (
            self.db.query(PersonnelStatus)
            .filter_by(personnel_id=personnel_id)
            .first()
        )
        if status:
            status.status = "on_dispatch"
            status.current_work_order_id = work_order.id

        self.db.commit()
        self.db.refresh(log)
        return log
