"""Explicit read-only queries for the Quality Data Explorer."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.session import session_scope
from models.database import (
    InspectionResult,
    Lot,
    LotMaterialUsage,
    Machine,
    MaterialLot,
    Product,
    Station,
)
from models.quality_context import (
    DataSummaryResponse,
    InspectionContext,
    LotContextSummary,
    MaterialUsageContext,
    QualityContextResponse,
)


class QualityContextNotFoundError(LookupError):
    """Raised when a requested lot does not exist."""


def _query_quality_context(session: Session, lot_id: str) -> QualityContextResponse:
    lot_row = session.execute(
        select(
            Lot.id.label("lot_id"),
            Product.sku.label("product"),
            Lot.total_units,
            Lot.good_units,
            Lot.started_at,
            Lot.completed_at,
            Lot.material_batch.label("legacy_material_batch"),
        )
        .join(Product, Product.id == Lot.product_id)
        .where(Lot.id == lot_id)
    ).one_or_none()
    if lot_row is None:
        raise QualityContextNotFoundError(f"未找到生产批次 {lot_id}，请检查批次编号是否正确。")

    material_rows = session.execute(
        select(
            LotMaterialUsage.usage_role,
            MaterialLot.id.label("material_lot_id"),
            MaterialLot.material_code,
            MaterialLot.supplier_code,
            MaterialLot.received_at,
            MaterialLot.incoming_quality_score,
            MaterialLot.moisture_pct,
        )
        .join(MaterialLot, MaterialLot.id == LotMaterialUsage.material_lot_id)
        .where(LotMaterialUsage.lot_id == lot_id)
        .order_by(LotMaterialUsage.usage_role)
    ).all()
    inspection_rows = session.execute(
        select(
            Station.code.label("station"),
            Machine.code.label("machine"),
            InspectionResult.inspection_type,
            InspectionResult.metric_name,
            InspectionResult.numeric_value,
            InspectionResult.lower_spec,
            InspectionResult.upper_spec,
            InspectionResult.result,
            InspectionResult.inspected_at,
        )
        .join(Station, Station.id == InspectionResult.station_id)
        .join(Machine, Machine.id == InspectionResult.machine_id)
        .where(InspectionResult.lot_id == lot_id)
        .order_by(InspectionResult.inspected_at, InspectionResult.id)
    ).all()

    return QualityContextResponse(
        lot=LotContextSummary(
            lot_id=lot_row.lot_id,
            product=lot_row.product,
            yield_percent=round(lot_row.good_units / lot_row.total_units * 100, 2),
            started_at=lot_row.started_at,
            completed_at=lot_row.completed_at,
            legacy_material_batch=lot_row.legacy_material_batch,
        ),
        materials=[MaterialUsageContext.model_validate(row._mapping) for row in material_rows],
        inspections=[InspectionContext.model_validate(row._mapping) for row in inspection_rows],
    )


def get_quality_context(lot_id: str, *, session: Session | None = None) -> QualityContextResponse:
    normalized_lot_id = lot_id.strip().upper()
    if session is not None:
        return _query_quality_context(session, normalized_lot_id)
    with session_scope() as managed_session:
        return _query_quality_context(managed_session, normalized_lot_id)


def _query_data_summary(session: Session) -> DataSummaryResponse:
    row = session.execute(
        select(
            select(func.count()).select_from(Lot).scalar_subquery().label("lot_count"),
            select(func.count())
            .select_from(MaterialLot)
            .scalar_subquery()
            .label("material_lot_count"),
            select(func.count())
            .select_from(LotMaterialUsage)
            .scalar_subquery()
            .label("material_usage_count"),
            select(func.count())
            .select_from(InspectionResult)
            .scalar_subquery()
            .label("inspection_result_count"),
            select(func.count())
            .select_from(InspectionResult)
            .where(InspectionResult.result == "fail")
            .scalar_subquery()
            .label("failed_inspection_count"),
        )
    ).one()
    return DataSummaryResponse.model_validate(row._mapping)


def get_data_summary(*, session: Session | None = None) -> DataSummaryResponse:
    if session is not None:
        return _query_data_summary(session)
    with session_scope() as managed_session:
        return _query_data_summary(managed_session)
