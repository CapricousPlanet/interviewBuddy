"""Composition root: reads config, builds adapters, injects them into services."""

# This is the only module that knows which adapter implements which port
# (architecture.md §2, rule 4). Nothing else imports from adapters/.

import logging

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.adapters.credentials.env_credentials import EnvCredentialProvider
from app.adapters.llm.anthropic_provider import AnthropicProvider
from app.adapters.llm.stub_provider import StubProvider
from app.adapters.persistence.sqlite_repository import SqliteAnswerRepository
from app.api.errors import install_error_handlers
from app.api.routers import answers, feedback, groups, questions
from app.config import LLM_API_KEY_NAME, Config
from app.ports.answer_repository import AnswerRepository
from app.ports.credential_provider import CredentialProvider
from app.ports.llm_provider import LLMProvider
from app.services.catalog_service import CatalogService
from app.services.feedback_service import FeedbackService
from app.services.question_service import QuestionService

logger = logging.getLogger(__name__)


def create_app(
    repository: AnswerRepository,
    llm_provider: LLMProvider,
    cors_origins: list[str],
) -> FastAPI:
    """Wire pre-built adapters into services and mount the HTTP routes."""
    app = FastAPI(title="interviewBuddy API", version="1.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.catalog_service = CatalogService(repository)
    app.state.feedback_service = FeedbackService(repository, llm_provider)
    # Reachable from no route by design: no v1 screen invokes question
    # generation, so the contract defines no endpoint for it.
    app.state.question_service = QuestionService(repository, llm_provider)

    install_error_handlers(app)
    for router in (groups.router, questions.router, answers.router, feedback.router):
        app.include_router(router)

    return app


def build_credential_provider(config: Config) -> CredentialProvider:
    """Choose the credential source named by CREDENTIAL_PROVIDER."""
    if config.credential_provider == "env":
        return EnvCredentialProvider()
    raise ValueError(
        f"Unknown CREDENTIAL_PROVIDER {config.credential_provider!r}. Expected 'env'."
    )


def build_llm_provider(config: Config, credentials: CredentialProvider) -> LLMProvider:
    """Choose the model vendor named by LLM_PROVIDER."""
    if config.llm_provider == "stub":
        logger.warning(
            "LLM_PROVIDER=stub: feedback is canned and never reaches a model. "
            "Do not use this for real practice."
        )
        return StubProvider()
    if config.llm_provider == "anthropic":
        # Fails loudly and early with the *name* of the missing secret, never
        # its value (ADR-0003).
        return AnthropicProvider(
            api_key=credentials.get_secret(LLM_API_KEY_NAME),
            model=config.llm_model,
            effort=config.llm_effort,
        )
    raise ValueError(
        f"Unknown LLM_PROVIDER {config.llm_provider!r}. Expected 'anthropic' or 'stub'."
    )


def build_app() -> FastAPI:
    """Build the configured application: `uvicorn app.main:build_app --factory`."""
    # A factory rather than a module-level `app`, so that importing this module
    # never demands a credential — only actually starting the server does.
    load_dotenv()
    config = Config.from_env()
    credentials = build_credential_provider(config)
    repository = SqliteAnswerRepository(config.database_path)
    llm_provider = build_llm_provider(config, credentials)
    return create_app(repository, llm_provider, config.cors_origins)
