from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ReportFilters(BaseModel):
    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def dates_are_ordered(self) -> "ReportFilters":
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.start_date > self.end_date
        ):
            raise ValueError("start_date must be on or before end_date")
        return self


class ReportSummary(BaseModel):
    total_tickets: int = Field(ge=0)
    open_tickets: int = Field(ge=0)
    resolved_tickets: int = Field(ge=0)
    unassigned_tickets: int = Field(ge=0)


class ReportBreakdownItem(BaseModel):
    label: str
    count: int = Field(ge=0)


class ReportTicket(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    status: str
    category: str
    priority: str
    requester_name: str
    assigned_agent_name: str | None
    date_created: datetime
    date_updated: datetime | None
    resolved_date: datetime | None


class TicketReportResponse(BaseModel):
    start_date: date | None
    end_date: date | None
    summary: ReportSummary
    by_status: list[ReportBreakdownItem]
    by_category: list[ReportBreakdownItem]
    by_agent: list[ReportBreakdownItem]
    tickets: list[ReportTicket]
