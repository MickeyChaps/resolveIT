from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.session import get_db
from app.internal.auth.service import get_current_agent
from app.internal.reports.schemas import ReportFilters, TicketReportResponse
from app.internal.reports.service import ReportsService

router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
    dependencies=[Depends(get_current_agent)],
)
reports_service = ReportsService()


def _report_filters(start_date: date | None, end_date: date | None) -> ReportFilters:
    if start_date is not None and end_date is not None and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start_date must be on or before end_date",
        )
    return ReportFilters(start_date=start_date, end_date=end_date)


@router.get("", response_model=TicketReportResponse)
async def get_report(
    session: Annotated[AsyncSession, Depends(get_db)],
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
) -> TicketReportResponse:
    return await reports_service.get_report(
        session, _report_filters(start_date, end_date)
    )


@router.get("/export")
async def export_report(
    session: Annotated[AsyncSession, Depends(get_db)],
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    report_format: Annotated[Literal["csv"], Query(alias="format")] = "csv",
) -> Response:
    csv_content = await reports_service.export_csv(
        session, _report_filters(start_date, end_date)
    )
    if csv_content is None:
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return Response(
        content=csv_content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                f'attachment; filename="ticket-report.{report_format}"'
            )
        },
    )
