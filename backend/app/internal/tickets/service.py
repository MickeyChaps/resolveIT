from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.models import Agents, Tickets, Users
from app.core.exceptions.exceptions import (
    EntityDoesNotExistError,
    InvalidOperationError,
    TicketAccessDeniedError,
)
from app.core.logging.logger import get_logger
from app.internal.shared.schemas import Status
from app.internal.tickets.schema import TicketCreate, TicketUpdate

logger = get_logger(__name__)


class TicketService:
    async def create_ticket(
        self,
        session: AsyncSession,
        requester_id: int,
        ticket_in: TicketCreate,
    ) -> Tickets:
        title = ticket_in.title.strip()
        description = ticket_in.description.strip()
        if not title or not description:
            raise InvalidOperationError("Ticket title and description cannot be empty")
        ticket_data: dict[str, object] = {
            "title": title,
            "description": description,
            "category": ticket_in.category,
            "priority": ticket_in.priority,
            "status": Status.OPEN,
            "requester_id": requester_id,
            "assigned_agent_id": None,
        }
        ticket = await Tickets.create_one(session, data=ticket_data)
        logger.info(
            "ticket_created",
            ticket_id=str(ticket.id),
            requester_id=str(requester_id),
            category=ticket_in.category.value,
            priority=ticket_in.priority.value,
        )
        return ticket

    async def get_ticket_by_id(
        self,
        session: AsyncSession,
        ticket_id: int,
        *,
        current_user: Users | Agents | None = None,
    ) -> Tickets:
        ticket = await Tickets.get_one(session, id=ticket_id)

        if current_user is not None:
            is_privileged = isinstance(current_user, Agents)
            is_owner = ticket.requester_id == current_user.id
            is_assignee = (
                isinstance(current_user, Agents)
                and ticket.assigned_agent_id == current_user.id
            )
            if not (is_privileged or is_owner or is_assignee):
                raise TicketAccessDeniedError("Not authorized to access this ticket")

        return ticket

    async def list_tickets(
        self,
        session: AsyncSession,
        *,
        requester_id: int | None = None,
        assigned_agent_id: int | None = None,
        status: Status | None = None,
        category: str | None = None,
    ) -> list[Tickets]:
        filters: dict[str, object] = {}
        if requester_id is not None:
            filters["requester_id"] = requester_id
        if assigned_agent_id is not None:
            filters["assigned_agent_id"] = assigned_agent_id
        if status is not None:
            filters["status"] = status
        if category is not None:
            filters["category"] = category

        return await Tickets.get_many(
            session,
            order_by=Tickets.date_created.desc(),
            **filters,
        )

    async def list_tickets_with_assigned_agent_names(
        self,
        session: AsyncSession,
        *,
        requester_id: int | None = None,
        assigned_agent_id: int | None = None,
        status: Status | None = None,
        category: str | None = None,
    ) -> list[tuple[Tickets, str | None]]:
        stmt = select(Tickets, Agents.first_name, Agents.last_name).outerjoin(
            Agents, Tickets.assigned_agent_id == Agents.id
        )
        if requester_id is not None:
            stmt = stmt.where(Tickets.requester_id == requester_id)
        if assigned_agent_id is not None:
            stmt = stmt.where(Tickets.assigned_agent_id == assigned_agent_id)
        if status is not None:
            stmt = stmt.where(Tickets.status == status)
        if category is not None:
            stmt = stmt.where(Tickets.category == category)

        rows = (await session.execute(stmt.order_by(Tickets.date_created.desc()))).all()
        return [
            (
                ticket,
                f"{first_name} {last_name}" if first_name is not None else None,
            )
            for ticket, first_name, last_name in rows
        ]

    async def update_ticket(
        self,
        session: AsyncSession,
        ticket_id: int,
        ticket_in: TicketUpdate,
        *,
        actor_id: int | None = None,
    ) -> Tickets:
        existing = await Tickets.get_one(session, id=ticket_id)
        updates: dict[str, object] = ticket_in.model_dump(exclude_unset=True)

        if not updates:
            return existing

        if "title" in updates and isinstance(updates["title"], str):
            updates["title"] = updates["title"].strip()
            if not updates["title"]:
                raise InvalidOperationError("Ticket title cannot be empty")
        if "description" in updates and isinstance(updates["description"], str):
            updates["description"] = updates["description"].strip()
            if not updates["description"]:
                raise InvalidOperationError("Ticket description cannot be empty")

        if "assigned_agent_id" in updates and updates["assigned_agent_id"] is not None:
            try:
                agent = await Agents.get_one(session, id=updates["assigned_agent_id"])
            except EntityDoesNotExistError as exc:
                raise InvalidOperationError("Assigned agent does not exist") from exc
            if not agent.is_active:
                raise InvalidOperationError("Cannot assign ticket to an inactive agent")

        if "status" in updates:
            new_status = updates["status"]
            if new_status in {Status.RESOLVED}:
                if existing.resolved_date is None:
                    updates["resolved_date"] = datetime.now(UTC)
            elif existing.status == Status.RESOLVED:
                updates["resolved_date"] = None

        updated = await Tickets.update_one(session, data=updates, id=ticket_id)
        logger.info(
            "ticket_updated",
            ticket_id=str(ticket_id),
            actor_id=str(actor_id) if actor_id else None,
            fields=sorted(updates.keys()),
        )
        return updated

    async def update_status(
        self,
        session: AsyncSession,
        ticket_id: int,
        new_status: Status,
        *,
        actor_id: int | None = None,
    ) -> Tickets:
        return await self.update_ticket(
            session,
            ticket_id,
            TicketUpdate(status=new_status),
            actor_id=actor_id,
        )

    async def assign_ticket(
        self,
        session: AsyncSession,
        ticket_id: int,
        agent_id: int,
        *,
        actor_id: int | None = None,
    ) -> Tickets:
        return await self.update_ticket(
            session,
            ticket_id,
            TicketUpdate(assigned_agent_id=agent_id),
            actor_id=actor_id,
        )

    async def claim_ticket(
        self,
        session: AsyncSession,
        ticket_id: int,
        agent_id: int,
    ) -> Tickets:
        agent = await Agents.get_one(session, id=agent_id)
        if not agent.is_active:
            raise InvalidOperationError("Cannot claim a ticket while inactive")

        ticket = await Tickets.claim_ticket(
            session, ticket_id=ticket_id, agent_id=agent_id
        )
        if ticket is None:
            await Tickets.get_one(session, id=ticket_id)
            raise InvalidOperationError("Ticket has already been assigned")

        logger.info(
            "ticket_claimed",
            ticket_id=str(ticket_id),
            agent_id=str(agent_id),
        )
        return ticket

    async def delete_ticket(
        self,
        session: AsyncSession,
        ticket_id: int,
        *,
        actor_id: int | None = None,
    ) -> None:
        await Tickets.delete_one(session, id=ticket_id)
        logger.info(
            "ticket_deleted",
            ticket_id=str(ticket_id),
            actor_id=str(actor_id) if actor_id else None,
        )
