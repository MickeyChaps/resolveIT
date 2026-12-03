from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.models import Tickets
from app.core.logging.logger import get_logger
from app.internal.dashboard.schemas import (
    BreakdownItem,
    BreakdownMetric,
    DashboardOverviewResponse,
    DashboardSummary,
    IssueActivityPoint,
)
from app.internal.shared.schemas import ActivityRange

logger = get_logger(__name__)

_MONTH_COUNTS = {
    ActivityRange.THREE_MONTHS: 3,
    ActivityRange.SIX_MONTHS: 6,
    ActivityRange.TWELVE_MONTHS: 12,
}


def shift_months(dt: datetime, months_back: int) -> datetime:
    year = dt.year
    month = dt.month - months_back
    while month <= 0:
        month += 12
        year -= 1
    return dt.replace(
        year=year, month=month, day=1, hour=0, minute=0, second=0, microsecond=0
    )


class DashboardService:
    @staticmethod
    def _summary(data: dict[str, Any]) -> DashboardSummary:
        metrics = data["summary"]
        return DashboardSummary(
            total_issues=metrics["total_tickets"],
            resolved=metrics["resolved_tickets"],
            unassigned=metrics["unassigned_tickets"],
            open=metrics["open_tickets"],
        )

    @staticmethod
    def _breakdown(rows: list[dict[str, Any]]) -> BreakdownMetric:
        items = [BreakdownItem(label=row["label"], count=row["count"]) for row in rows]
        return BreakdownMetric(
            total=sum(item.count for item in items),
            items=items,
        )

    async def get_summary(self, session: AsyncSession) -> DashboardSummary:
        data = await Tickets.get_ticket_report_data(session, include_tickets=False)
        return self._summary(data)

    async def get_issue_activity(
        self,
        session: AsyncSession,
        activity_range: ActivityRange = ActivityRange.SIX_MONTHS,
    ) -> list[IssueActivityPoint]:
        months_count = _MONTH_COUNTS[activity_range]
        now = datetime.now(UTC)
        start_dt = shift_months(now, months_count - 1)
        data = await Tickets.get_ticket_report_data(
            session, start_at=start_dt, include_tickets=False
        )
        counts_by_ym = {
            (row["month"].year, row["month"].month): (
                row["created"],
                row["resolved"],
            )
            for row in data["activity"]
        }

        return [
            IssueActivityPoint(
                month=(month := shift_months(now, months_count - 1 - index)).strftime(
                    "%b"
                ),
                created=counts_by_ym.get((month.year, month.month), (0, 0))[0],
                resolved=counts_by_ym.get((month.year, month.month), (0, 0))[1],
            )
            for index in range(months_count)
        ]

    async def get_issues_by_category(self, session: AsyncSession) -> BreakdownMetric:
        data = await Tickets.get_ticket_report_data(session, include_tickets=False)
        return self._breakdown(data["by_category"])

    async def get_issues_by_agent(self, session: AsyncSession) -> BreakdownMetric:
        data = await Tickets.get_ticket_report_data(session, include_tickets=False)
        return self._breakdown(data["by_agent"])

    async def get_overview(
        self,
        session: AsyncSession,
        activity_range: ActivityRange = ActivityRange.SIX_MONTHS,
    ) -> DashboardOverviewResponse:
        months_count = _MONTH_COUNTS[activity_range]
        now = datetime.now(UTC)
        data = await Tickets.get_ticket_report_data(
            session,
            start_at=shift_months(now, months_count - 1),
            include_tickets=False,
        )
        counts_by_ym = {
            (row["month"].year, row["month"].month): (
                row["created"],
                row["resolved"],
            )
            for row in data["activity"]
        }
        activity = [
            IssueActivityPoint(
                month=(month := shift_months(now, months_count - 1 - index)).strftime(
                    "%b"
                ),
                created=counts_by_ym.get((month.year, month.month), (0, 0))[0],
                resolved=counts_by_ym.get((month.year, month.month), (0, 0))[1],
            )
            for index in range(months_count)
        ]

        summary = self._summary(data)
        by_category = self._breakdown(data["by_category"])
        by_agent = self._breakdown(data["by_agent"])
        logger.info(
            "dashboard_overview_loaded",
            range=activity_range.value,
            total_issues=summary.total_issues,
        )
        return DashboardOverviewResponse(
            range=activity_range,
            summary=summary,
            activity=activity,
            by_category=by_category,
            by_agent=by_agent,
        )
