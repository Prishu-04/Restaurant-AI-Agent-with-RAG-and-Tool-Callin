"""Composition root for application services and concrete adapters."""

from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.adapters.outbound.documents.file_parser import FileDocumentParser
from app.adapters.outbound.embeddings.sentence_transformer import SentenceTransformerEmbeddings
from app.adapters.outbound.llm.gemini import GeminiProvider
from app.adapters.outbound.llm.ollama import OllamaProvider
from app.adapters.outbound.persistence.database import (
    SqlAlchemyDatabaseReadiness,
    create_database_engine,
    create_session_factory,
)
from app.adapters.outbound.persistence.seed_data import SqlAlchemyDemoDataSeeder
from app.adapters.outbound.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.adapters.outbound.security.pbkdf2_password_hasher import Pbkdf2PasswordHasher
from app.application.agent.orchestrator import RestaurantAgent
from app.application.ports.llm_provider import LLMProvider
from app.application.ports.readiness import DatabaseReadiness
from app.application.services.chunk_documents import DocumentChunker
from app.application.tools.registry import ToolRegistry
from app.application.use_cases.authenticate_demo_session import AuthenticateDemoSession
from app.application.use_cases.browse_public_menu import BrowsePublicMenu
from app.application.use_cases.chat_history import ChatHistory
from app.application.use_cases.check_readiness import CheckReadiness
from app.application.use_cases.check_reservation_availability import CheckReservationAvailability
from app.application.use_cases.confirm_pending_action import ConfirmPendingAction
from app.application.use_cases.find_reservations_for_availability import (
    FindReservationsForAvailability,
)
from app.application.use_cases.get_handoff_status import GetHandoffStatus
from app.application.use_cases.get_menu_item_details import GetMenuItemDetails
from app.application.use_cases.get_order_status import GetOrderStatus
from app.application.use_cases.get_pending_action import GetPendingAction
from app.application.use_cases.get_reservation import GetReservation
from app.application.use_cases.ingest_documents import IngestDocuments
from app.application.use_cases.propose_reservation import ProposeReservation
from app.application.use_cases.propose_reservation_cancellation import (
    ProposeReservationCancellation,
)
from app.application.use_cases.reject_pending_action import RejectPendingAction
from app.application.use_cases.request_human_handoff import RequestHumanHandoff
from app.application.use_cases.retrieve_knowledge import RetrieveKnowledge
from app.application.use_cases.search_menu import SearchMenu
from app.application.use_cases.seed_demo_data import SeedDemoData
from app.application.use_cases.staff_authentication import StaffAuthentication
from app.application.use_cases.staff_workspace import StaffWorkspace
from app.core.config import Settings


@dataclass(slots=True)
class Container:
    check_readiness: CheckReadiness
    browse_public_menu: BrowsePublicMenu
    search_menu: SearchMenu
    get_order_status: GetOrderStatus
    get_reservation: GetReservation
    find_reservations_for_availability: FindReservationsForAvailability
    get_menu_item_details: GetMenuItemDetails
    check_reservation_availability: CheckReservationAvailability
    propose_reservation: ProposeReservation
    propose_reservation_cancellation: ProposeReservationCancellation
    confirm_pending_action: ConfirmPendingAction
    request_human_handoff: RequestHumanHandoff
    tool_registry: ToolRegistry = field(init=False)
    authenticate_demo_session: AuthenticateDemoSession
    staff_authentication: StaffAuthentication
    staff_workspace: StaffWorkspace
    reject_pending_action: RejectPendingAction
    seed_demo_data: SeedDemoData
    ingest_documents: IngestDocuments
    retrieve_knowledge: RetrieveKnowledge
    chat_history: ChatHistory = field(init=False)
    get_pending_action: GetPendingAction = field(init=False)
    get_handoff_status: GetHandoffStatus = field(init=False)
    session_factory: async_sessionmaker[AsyncSession]
    agent: RestaurantAgent = field(init=False)
    llm_provider: LLMProvider
    engine: AsyncEngine | None = None

    async def close(self) -> None:
        if self.engine is not None:
            await self.engine.dispose()
        close = getattr(self.llm_provider, "close", None)
        if close is not None:
            await close()


def build_container(settings: Settings, readiness: DatabaseReadiness | None = None) -> Container:
    engine = create_database_engine(settings.database_url)
    session_factory: async_sessionmaker[AsyncSession] = create_session_factory(engine)

    def uow_factory() -> SqlAlchemyUnitOfWork:
        return SqlAlchemyUnitOfWork(session_factory)

    if readiness is not None:
        readiness_adapter = readiness
    else:
        readiness_adapter = SqlAlchemyDatabaseReadiness(engine)

    embedder = SentenceTransformerEmbeddings(
        settings.embedding_model, settings.embedding_dimensions
    )
    chunker = DocumentChunker(settings.ingestion_chunk_size, settings.ingestion_chunk_overlap)
    if settings.llm_provider == "gemini":
        provider: LLMProvider = GeminiProvider(
            settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else None,
            settings.gemini_model,
        )
    else:
        provider = OllamaProvider(
            settings.ollama_base_url, settings.ollama_model, settings.agent_timeout_seconds
        )
    container = Container(
        check_readiness=CheckReadiness(readiness_adapter),
        browse_public_menu=BrowsePublicMenu(uow_factory),
        authenticate_demo_session=AuthenticateDemoSession(uow_factory),
        staff_authentication=StaffAuthentication(uow_factory, Pbkdf2PasswordHasher()),
        staff_workspace=StaffWorkspace(uow_factory),
        reject_pending_action=RejectPendingAction(uow_factory),
        search_menu=SearchMenu(uow_factory),
        get_order_status=GetOrderStatus(uow_factory),
        get_reservation=GetReservation(uow_factory),
        find_reservations_for_availability=FindReservationsForAvailability(uow_factory),
        get_menu_item_details=GetMenuItemDetails(uow_factory),
        check_reservation_availability=CheckReservationAvailability(uow_factory),
        propose_reservation=ProposeReservation(uow_factory, settings.action_ttl_minutes),
        propose_reservation_cancellation=ProposeReservationCancellation(
            uow_factory, settings.action_ttl_minutes
        ),
        confirm_pending_action=ConfirmPendingAction(uow_factory),
        request_human_handoff=RequestHumanHandoff(uow_factory),
        seed_demo_data=SeedDemoData(SqlAlchemyDemoDataSeeder(session_factory)),
        ingest_documents=IngestDocuments(FileDocumentParser(), embedder, uow_factory, chunker),
        retrieve_knowledge=RetrieveKnowledge(
            embedder,
            uow_factory,
            settings.retrieval_top_k,
            settings.retrieval_min_score,
        ),
        session_factory=session_factory,
        llm_provider=provider,
        engine=engine,
    )
    container.tool_registry = ToolRegistry(container)
    container.chat_history = ChatHistory(uow_factory)
    container.get_pending_action = GetPendingAction(uow_factory)
    container.get_handoff_status = GetHandoffStatus(uow_factory)
    container.agent = RestaurantAgent(
        provider,
        container.tool_registry,
        container.retrieve_knowledge,
        settings.timezone,
        settings.agent_max_tool_turns,
        settings.agent_timeout_seconds,
        settings.agent_max_context_chars,
    )
    return container
