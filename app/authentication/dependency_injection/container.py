"""Dependency-injection container for the authentication app.

Uses ``dependency-injector`` singleton providers to wire the concrete
persistence adapters into the domain controllers. This is the only place where
concrete implementations are chosen: swapping, say, the session store for a
Redis adapter is a one-line change here and nothing else in the codebase moves.
"""

from dependency_injector import containers, providers

from ..domain.controllers import (
    IntrospectController,
    LoginController,
    LogoutController,
    RegisterController,
)
from ..persistence.session_memory import SessionInMemoryPersistenceService
from ..persistence.user_postgres import UserVOPostgresPersistenceService


class AuthenticationContainer(containers.DeclarativeContainer):
    # Persistence adapters (singletons: one instance per process).
    user_persistence = providers.Singleton(UserVOPostgresPersistenceService)
    session_persistence = providers.Singleton(SessionInMemoryPersistenceService)

    # Controllers, each receiving only the ports it needs.
    register_controller = providers.Singleton(RegisterController, user_persistence=user_persistence)
    login_controller = providers.Singleton(
        LoginController,
        user_persistence=user_persistence,
        session_persistence=session_persistence,
    )
    logout_controller = providers.Singleton(
        LogoutController, session_persistence=session_persistence
    )
    introspect_controller = providers.Singleton(
        IntrospectController,
        user_persistence=user_persistence,
        session_persistence=session_persistence,
    )


# Process-wide singleton container.
container = AuthenticationContainer()
