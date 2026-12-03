from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.session import get_db
from app.internal.auth.service import get_current_agent
from app.internal.dashboard.schemas import (
    ActivityRange,
    BreakdownMetric,
    DashboardOverviewResponse,
    DashboardSummary,
    IssueActivityPoint,
)
from app.internal.dashboard.service import DashboardService

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
    dependencies=[Depends(get_current_agent)],
)
dashboard_service = DashboardService()


@router.get("/overview", response_model=DashboardOverviewResponse)
async def get_dashboard_overview(
    session: Annotated[AsyncSession, Depends(get_db)],
    range: ActivityRange = Query(default=ActivityRange.SIX_MONTHS),
) -> DashboardOverviewResponse:
    return await dashboard_service.get_overview(session, activity_range=range)


@router.get("/summary", response_model=DashboardSummary)
async def get_dashboard_summary(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> DashboardSummary:
    return await dashboard_service.get_summary(session)


@router.get("/activity", response_model=list[IssueActivityPoint])
async def get_issue_activity(
    session: Annotated[AsyncSession, Depends(get_db)],
    range: ActivityRange = Query(default=ActivityRange.SIX_MONTHS),
) -> list[IssueActivityPoint]:
    return await dashboard_service.get_issue_activity(session, activity_range=range)


@router.get("/by-category", response_model=BreakdownMetric)
async def get_issues_by_category(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> BreakdownMetric:
    return await dashboard_service.get_issues_by_category(session)


@router.get("/by-agent", response_model=BreakdownMetric)
async def get_issues_by_agent(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> BreakdownMetric:
    return await dashboard_service.get_issues_by_agent(session)
