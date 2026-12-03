import csv
from datetime import UTC, datetime, time, timedelta
from io import StringIO

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.models import Tickets
from app.internal.reports.schemas import (
    ReportFilters,
    ReportSummary,
    TicketReportResponse,
)


class ReportsService:
    @staticmethod
    def _safe_csv_value(value: object) -> object:
        if isinstance(value, str) and value.lstrip(" \t\r\n").startswith(
            ("=", "+", "-", "@")
        ):
            return f"'{value}"
        return value

    @staticmethod
    def _date_bounds(filters: ReportFilters) -> tuple[datetime | None, datetime | None]:
        start_at = (
            datetime.combine(filters.start_date, time.min, tzinfo=UTC)
            if filters.start_date is not None
            else None
        )
        end_before = (
            datetime.combine(
                filters.end_date + timedelta(days=1),
                time.min,
                tzinfo=UTC,
            )
            if filters.end_date is not None
            else None
        )
        return start_at, end_before

    async def get_report(
        self, session: AsyncSession, filters: ReportFilters
    ) -> TicketReportResponse:
        start_at, end_before = self._date_bounds(filters)
        data = await Tickets.get_ticket_report_data(
            session, start_at=start_at, end_before=end_before
        )
        return TicketReportResponse(
            start_date=filters.start_date,
            end_date=filters.end_date,
            summary=ReportSummary(**data["summary"]),
            by_status=data["by_status"],
            by_category=data["by_category"],
            by_agent=data["by_agent"],
            tickets=data["tickets"],
        )

    async def export_csv(
        self, session: AsyncSession, filters: ReportFilters
    ) -> str | None:
        start_at, end_before = self._date_bounds(filters)
        data = await Tickets.get_ticket_report_data(
            session, start_at=start_at, end_before=end_before
        )
        rows = data["tickets"]
        if not rows:
            return None

        output = StringIO(newline="")
        writer = csv.writer(output)
        columns = (
            "id",
            "title",
            "status",
            "category",
            "priority",
            "requester_name",
            "assigned_agent_name",
            "date_created",
            "date_updated",
            "resolved_date",
        )
        writer.writerow(columns)
        for row in rows:
            writer.writerow(
                [
                    self._safe_csv_value(row[column].isoformat())
                    if isinstance(row[column], datetime)
                    else self._safe_csv_value(row[column])
                    for column in columns
                ]
            )
        return output.getvalue()
