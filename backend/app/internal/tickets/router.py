import csv
from io import StringIO
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.models import Agents, Users
from app.core.database.session import get_db
from app.core.exceptions.exceptions import (
    EntityDoesNotExistError,
    InvalidOperationError,
    TicketAccessDeniedError,
)
from app.internal.auth.service import get_current_principal, get_current_user
from app.internal.shared.schemas import Role, Status
from app.internal.tickets.schema import (
    TicketAssign,
    TicketCreate,
    TicketResponse,
    TicketStatusUpdate,
    TicketUpdate,
)
from app.internal.tickets.service import TicketService

router = APIRouter(prefix="/tickets", tags=["Tickets"])
ticket_service = TicketService()


def _is_privileged(user: Users | Agents) -> bool:
    return isinstance(user, Agents)


def _require_privileged(user: Users | Agents) -> None:
    if not _is_privileged(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only agents or admins can perform this action",
        )


def _require_senior_agent(user: Users | Agents) -> None:
    if not isinstance(user, Agents) or user.role != Role.SENIOR_AGENT.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Senior agent access required",
        )


@router.post(
    "/create",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_ticket(
    ticket_in: TicketCreate,
    session: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[Users | Agents, Depends(get_current_principal)],
) -> TicketResponse:
    try:
        ticket = await ticket_service.create_ticket(
            session,
            requester_id=current_user.id,
            ticket_in=ticket_in,
        )
        await session.commit()
        return TicketResponse.model_validate(ticket)
    except InvalidOperationError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get("/all-tickets", response_model=list[TicketResponse])
async def list_tickets(
    session: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[Users | Agents, Depends(get_current_principal)],
    ticket_status: Status | None = Query(default=None, alias="status"),
    category: str | None = Query(default=None),
    assigned_to_me: bool = Query(default=False),
) -> list[TicketResponse]:
    requester_filter: int | None = None
    agent_filter: int | None = None

    if _is_privileged(current_user):
        if assigned_to_me:
            agent_filter = current_user.id
    else:
        # Standard users can only list their own tickets
        requester_filter = current_user.id

    tickets = await ticket_service.list_tickets_with_assigned_agent_names(
        session,
        requester_id=requester_filter,
        assigned_agent_id=agent_filter,
        status=ticket_status,
        category=category,
    )
    return [
        TicketResponse.model_validate(ticket).model_copy(
            update={"assigned_agent_name": assigned_agent_name}
        )
        for ticket, assigned_agent_name in tickets
    ]


@router.get("/export")
async def export_my_tickets(
    session: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[Users, Depends(get_current_user)],
) -> Response:
    tickets = await ticket_service.list_tickets(
        session, requester_id=current_user.id
    )
    output = StringIO(newline="")
    writer = csv.writer(output)
    columns = (
        "id",
        "title",
        "description",
        "status",
        "category",
        "priority",
        "date_created",
        "resolved_date",
    )
    writer.writerow(columns)
    for ticket in tickets:
        values = []
        for column in columns:
            value = getattr(ticket, column)
            if hasattr(value, "isoformat"):
                value = value.isoformat()
            if isinstance(value, str) and value.lstrip(" \t\r\n").startswith(
                ("=", "+", "-", "@")
            ):
                value = f"'{value}"
            values.append(value)
        writer.writerow(values)
    return Response(
        content=output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="my-tickets.csv"'
        },
    )


@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(
    ticket_id: int,
    session: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[Users | Agents, Depends(get_current_principal)],
) -> TicketResponse:
    try:
        ticket = await ticket_service.get_ticket_by_id(
            session,
            ticket_id=ticket_id,
            current_user=current_user,
        )
        return TicketResponse.model_validate(ticket)
    except EntityDoesNotExistError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        ) from exc
    except TicketAccessDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.patch("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: int,
    ticket_in: TicketUpdate,
    session: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[Users | Agents, Depends(get_current_principal)],
) -> TicketResponse:
    try:
        existing = await ticket_service.get_ticket_by_id(
            session,
            ticket_id=ticket_id,
            current_user=current_user,
        )

        # Requesters may edit details, but not status or assignment.
        if not _is_privileged(current_user):
            if existing.requester_id != current_user.id:
                raise TicketAccessDeniedError("Not authorized to update this ticket")
            if {"assigned_agent_id", "status"} & ticket_in.model_fields_set:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=(
                        "Only agents or admins can change ticket status or assignment"
                    ),
                )
        elif (
            "assigned_agent_id" in ticket_in.model_fields_set
            and isinstance(current_user, Agents)
            and current_user.role != Role.SENIOR_AGENT.value
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only senior agents can assign tickets",
            )

        updated = await ticket_service.update_ticket(
            session,
            ticket_id=ticket_id,
            ticket_in=ticket_in,
            actor_id=current_user.id,
        )
        await session.commit()
        return TicketResponse.model_validate(updated)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        ) from exc
    except TicketAccessDeniedError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except InvalidOperationError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.patch("/{ticket_id}/status", response_model=TicketResponse)
async def update_ticket_status(
    ticket_id: int,
    status_in: TicketStatusUpdate,
    session: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[Users | Agents, Depends(get_current_principal)],
) -> TicketResponse:
    _require_senior_agent(current_user)
    try:
        updated = await ticket_service.update_status(
            session,
            ticket_id=ticket_id,
            new_status=status_in.status,
            actor_id=current_user.id,
        )
        await session.commit()
        return TicketResponse.model_validate(updated)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        ) from exc
    except InvalidOperationError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.patch("/{ticket_id}/assign", response_model=TicketResponse)
async def assign_ticket(
    ticket_id: int,
    assign_in: TicketAssign,
    session: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[Users | Agents, Depends(get_current_principal)],
) -> TicketResponse:
    _require_privileged(current_user)
    try:
        updated = await ticket_service.assign_ticket(
            session,
            ticket_id=ticket_id,
            agent_id=assign_in.assigned_agent_id,
            actor_id=current_user.id,
        )
        await session.commit()
        return TicketResponse.model_validate(updated)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        ) from exc
    except InvalidOperationError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_ticket(
    ticket_id: int,
    session: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[Users | Agents, Depends(get_current_principal)],
) -> None:
    _require_privileged(current_user)
    try:
        await ticket_service.delete_ticket(
            session,
            ticket_id=ticket_id,
            actor_id=current_user.id,
        )
        await session.commit()
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        ) from exc
