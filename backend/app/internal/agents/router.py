from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.models import Agents
from app.core.database.session import get_db
from app.core.exceptions.exceptions import (
    AgentAlreadyExistsError,
    EntityDoesNotExistError,
    IntegrityError,
    InvalidAgentCredentialsError,
    InvalidOperationError,
)
from app.internal.agents.schemas import (
    AgentCommentCreate,
    AgentCommentResponse,
    AgentCreate,
    AgentPasswordChange,
    AgentResponse,
    AgentTicketAssign,
    AgentTicketStatusUpdate,
    AgentUpdate,
)
from app.internal.agents.service import AgentsService
from app.internal.auth.service import get_current_agent, only_admins
from app.internal.tickets.schema import TicketResponse
from app.internal.tickets.service import TicketService

router = APIRouter(prefix="/agents", tags=["Agents"])
agents_service = AgentsService()
ticket_service = TicketService()


@router.post(
    "",
    response_model=AgentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(only_admins)],
)
async def create_agent(
    agent_in: AgentCreate,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AgentResponse:
    try:
        agent = await agents_service.create_agent(session, agent_in)
        await session.commit()
        return AgentResponse.model_validate(agent)
    except (AgentAlreadyExistsError, IntegrityError) as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc


@router.get(
    "",
    response_model=list[AgentResponse],
    dependencies=[Depends(get_current_agent)],
)
async def list_agents(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> list[AgentResponse]:
    agents = await Agents.get_many(session, order_by=Agents.last_name.asc())
    return [AgentResponse.model_validate(agent) for agent in agents]


@router.get("/me", response_model=AgentResponse)
async def get_my_agent_profile(
    current_agent: Annotated[Agents, Depends(get_current_agent)],
) -> AgentResponse:
    return AgentResponse.model_validate(current_agent)


@router.patch("/me", response_model=AgentResponse)
async def update_my_agent_profile(
    profile_in: AgentUpdate,
    current_agent: Annotated[Agents, Depends(get_current_agent)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AgentResponse:
    profile_in = AgentUpdate.model_validate(
        profile_in.model_dump(exclude_unset=True, exclude={"role"})
    )
    try:
        agent = await agents_service.update_profile(
            session, current_agent.id, profile_in
        )
        await session.commit()
        return AgentResponse.model_validate(agent)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found"
        ) from exc


@router.put("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_my_agent_password(
    change: AgentPasswordChange,
    current_agent: Annotated[Agents, Depends(get_current_agent)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    try:
        await agents_service.change_password(session, current_agent.id, change)
        await session.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except InvalidAgentCredentialsError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc


@router.post(
    "/tickets/{ticket_id}/claim",
    response_model=TicketResponse,
)
async def claim_ticket(
    ticket_id: int,
    current_agent: Annotated[Agents, Depends(get_current_agent)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TicketResponse:
    try:
        ticket = await ticket_service.claim_ticket(
            session, ticket_id=ticket_id, agent_id=current_agent.id
        )
        await session.commit()
        return TicketResponse.model_validate(ticket)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found"
        ) from exc
    except InvalidOperationError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=exc.message
        ) from exc


@router.patch(
    "/tickets/{ticket_id}/assign",
    response_model=TicketResponse,
    dependencies=[Depends(only_admins)],
)
async def assign_ticket(
    ticket_id: int,
    assignment: AgentTicketAssign,
    current_agent: Annotated[Agents, Depends(get_current_agent)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TicketResponse:
    try:
        ticket = await ticket_service.assign_ticket(
            session,
            ticket_id=ticket_id,
            agent_id=assignment.assigned_agent_id,
            actor_id=current_agent.id,
        )
        await session.commit()
        return TicketResponse.model_validate(ticket)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket or agent not found",
        ) from exc
    except InvalidOperationError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message
        ) from exc


@router.patch(
    "/tickets/{ticket_id}/status",
    response_model=TicketResponse,
)
async def update_ticket_status(
    ticket_id: int,
    status_in: AgentTicketStatusUpdate,
    current_agent: Annotated[Agents, Depends(get_current_agent)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TicketResponse:
    try:
        ticket = await ticket_service.update_status(
            session,
            ticket_id=ticket_id,
            new_status=status_in.status,
            actor_id=current_agent.id,
        )
        await session.commit()
        return TicketResponse.model_validate(ticket)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found"
        ) from exc
    except InvalidOperationError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message
        ) from exc


@router.post(
    "/tickets/{ticket_id}/comments",
    response_model=AgentCommentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_ticket_comment(
    ticket_id: int,
    comment_in: AgentCommentCreate,
    current_agent: Annotated[Agents, Depends(get_current_agent)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AgentCommentResponse:
    try:
        comment = await agents_service.create_comment(
            session,
            ticket_id=ticket_id,
            agent_id=current_agent.id,
            comment_in=comment_in,
        )
        await session.commit()
        return AgentCommentResponse.model_validate(comment)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found"
        ) from exc


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: int,
    session: Annotated[AsyncSession, Depends(get_db)],
    current_agent: Annotated[Agents, Depends(get_current_agent)],
) -> AgentResponse:
    if current_agent.id != agent_id and current_agent.role != "SENIOR_AGENT":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Senior agent access required",
        )
    try:
        agent = await agents_service.get_agent_by_id(session, agent_id)
        return AgentResponse.model_validate(agent)
    except EntityDoesNotExistError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found"
        ) from exc


@router.patch(
    "/{agent_id}",
    response_model=AgentResponse,
    dependencies=[Depends(only_admins)],
)
async def update_agent(
    agent_id: int,
    profile_in: AgentUpdate,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AgentResponse:
    try:
        agent = await agents_service.update_profile(session, agent_id, profile_in)
        await session.commit()
        return AgentResponse.model_validate(agent)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found"
        ) from exc


@router.patch(
    "/{agent_id}/active",
    response_model=AgentResponse,
    dependencies=[Depends(only_admins)],
)
async def set_agent_active_status(
    agent_id: int,
    is_active: bool,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AgentResponse:
    try:
        agent = await agents_service.set_active_status(session, agent_id, is_active)
        await session.commit()
        return AgentResponse.model_validate(agent)
    except EntityDoesNotExistError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found"
        ) from exc
