from pydantic import BaseModel, Field

from app.internal.shared.schemas import ActivityRange


class DashboardSummary(BaseModel):
    total_issues: int = Field(ge=0)
    resolved: int = Field(ge=0)
    unassigned: int = Field(ge=0)
    open: int = Field(ge=0)


class IssueActivityPoint(BaseModel):
    month: str
    created: int = Field(ge=0)
    resolved: int = Field(ge=0)


class BreakdownItem(BaseModel):
    label: str
    count: int = Field(ge=0)


class BreakdownMetric(BaseModel):
    total: int = Field(ge=0)
    items: list[BreakdownItem]


class DashboardOverviewResponse(BaseModel):
    range: ActivityRange
    summary: DashboardSummary
    activity: list[IssueActivityPoint]
    by_category: BreakdownMetric
    by_agent: BreakdownMetric
