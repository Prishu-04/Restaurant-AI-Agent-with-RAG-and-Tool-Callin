"""Composition root for application services and concrete adapters."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.adapters.outbound.documents.file_parser import FileDocumentParser
from app.adapters.outbound.embeddings.sentence_transformer import SentenceTransformerEmbeddings
from app.adapters.outbound.persistence.database import (
    SqlAlchemyDatabaseReadiness,
    create_database_engine,
    create_session_factory,
)
from app.adapters.outbound.persistence.seed_data import SqlAlchemyDemoDataSeeder
from app.adapters.outbound.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.application.ports.readiness import DatabaseReadiness
from app.application.services.chunk_documents import DocumentChunker
from app.application.use_cases.check_readiness import CheckReadiness
from app.application.use_cases.find_reservations_for_availability import (
    FindReservationsForAvailability,
)
from app.application.use_cases.get_order_status import GetOrderStatus
from app.application.use_cases.get_reservation import GetReservation
from app.application.use_cases.ingest_documents import IngestDocuments
from app.application.use_cases.retrieve_knowledge import RetrieveKnowledge
from app.application.use_cases.search_menu import SearchMenu
from app.application.use_cases.seed_demo_data import SeedDemoData
from app.core.config import Settings


@dataclass(slots=True)
class Container:
    check_readiness: CheckReadiness
    search_menu: SearchMenu
    get_order_status: GetOrderStatus
    get_reservation: GetReservation
    find_reservations_for_availability: FindReservationsForAvailability
    seed_demo_data: SeedDemoData
    ingest_documents: IngestDocuments
    retrieve_knowledge: RetrieveKnowledge
    engine: AsyncEngine | None = None

    async def close(self) -> None:
        if self.engine is not None:
            await self.engine.dispose()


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
    return Container(
        check_readiness=CheckReadiness(readiness_adapter),
        search_menu=SearchMenu(uow_factory),
        get_order_status=GetOrderStatus(uow_factory),
        get_reservation=GetReservation(uow_factory),
        find_reservations_for_availability=FindReservationsForAvailability(uow_factory),
        seed_demo_data=SeedDemoData(SqlAlchemyDemoDataSeeder(session_factory)),
        ingest_documents=IngestDocuments(FileDocumentParser(), embedder, uow_factory, chunker),
        retrieve_knowledge=RetrieveKnowledge(
            embedder,
            uow_factory,
            settings.retrieval_top_k,
            settings.retrieval_min_score,
        ),
        engine=engine,
    )
