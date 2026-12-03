from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import hash_password, verify_password
from app.core.database.models import Agents, Comments, Tickets, Users
from app.core.exceptions.exceptions import (
    AgentAlreadyExistsError,
    EntityDoesNotExistError,
    InactiveAgentError,
    InvalidAgentCredentialsError,
    InvalidOperationError,
)
from app.core.logging.logger import get_logger
from app.internal.agents.schemas import (
    AgentCommentCreate,
    AgentCreate,
    AgentPasswordChange,
    AgentUpdate,
)

logger = get_logger(__name__)


class AgentsService:
    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.lower().strip()

    async def create_agent(
        self, session: AsyncSession, agent_in: AgentCreate
    ) -> Agents:
        normalized_email = self._normalize_email(str(agent_in.email))
        if await Agents.is_exists(
            session, email=normalized_email
        ) or await Users.is_exists(session, email=normalized_email):
            raise AgentAlreadyExistsError(
                f"Agent with email '{normalized_email}' already exists"
            )

        agent = await Agents.create_one(
            session,
            data={
                "email": normalized_email,
                "first_name": agent_in.first_name.strip(),
                "last_name": agent_in.last_name.strip(),
                "password": hash_password(agent_in.password),
                "department_id": agent_in.department_id,
                "role": agent_in.role.value,
                "is_active": True,
            },
        )
        logger.info("agent_created", agent_id=str(agent.id), email=normalized_email)
        return agent

    async def get_agent_by_id(self, session: AsyncSession, agent_id: int) -> Agents:
        return await Agents.get_one(session, id=agent_id)

    async def get_agent_by_email(self, session: AsyncSession, email: str) -> Agents:
        return await Agents.get_one(session, email=self._normalize_email(email))

    async def authenticate_agent(
        self, session: AsyncSession, email: str, password: str
    ) -> Agents:
        try:
            agent = await self.get_agent_by_email(session, email)
        except EntityDoesNotExistError as exc:
            raise InvalidAgentCredentialsError("Invalid email or password") from exc

        if not verify_password(password, agent.password):
            raise InvalidAgentCredentialsError("Invalid email or password")
        if not agent.is_active:
            raise InactiveAgentError("Agent account is inactive")
        return agent

    async def update_profile(
        self, session: AsyncSession, agent_id: int, profile_in: AgentUpdate
    ) -> Agents:
        updates = profile_in.model_dump(exclude_unset=True)
        if "first_name" in updates and updates["first_name"] is not None:
            updates["first_name"] = updates["first_name"].strip()
        if "last_name" in updates and updates["last_name"] is not None:
            updates["last_name"] = updates["last_name"].strip()
        if "role" in updates and updates["role"] is not None:
            updates["role"] = updates["role"].value
        return await Agents.update_one(session, data=updates, id=agent_id)

    async def change_password(
        self,
        session: AsyncSession,
        agent_id: int,
        change: AgentPasswordChange,
    ) -> None:
        agent = await self.get_agent_by_id(session, agent_id)
        if not verify_password(change.old_password, agent.password):
            raise InvalidAgentCredentialsError("Current password is incorrect")
        await Agents.update_one(
            session,
            data={"password": hash_password(change.new_password)},
            id=agent_id,
        )

    async def set_active_status(
        self, session: AsyncSession, agent_id: int, is_active: bool
    ) -> Agents:
        return await Agents.update_one(
            session, data={"is_active": is_active}, id=agent_id
        )

    async def create_comment(
        self,
        session: AsyncSession,
        *,
        ticket_id: int,
        agent_id: int,
        comment_in: AgentCommentCreate,
    ) -> Comments:
        content = comment_in.content.strip()
        if not content:
            raise InvalidOperationError("Comment content cannot be empty")
        await Tickets.get_one(session, id=ticket_id)
        return await Comments.create_one(
            session,
            data={
                "ticket_id": ticket_id,
                "agent_comments_id": agent_id,
                "user_comments_id": None,
                "content": content,
            },
        )
