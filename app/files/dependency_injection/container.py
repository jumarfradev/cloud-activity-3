"""Dependency-injection container for the files app."""

from dependency_injector import containers, providers

from app.config import settings

from ..domain.controllers import (
    CreateFileController,
    DeleteFileController,
    GetFileController,
    ListFilesController,
    MergeFilesController,
    UploadFileContentController,
)
from ..persistence.auth_http import HttpAuthenticationService
from ..persistence.file_postgres import FilePostgresPersistenceService
from ..persistence.file_storage_local import LocalFileStorageService
from ..persistence.pdf_merger import PypdfMergerService


class FilesContainer(containers.DeclarativeContainer):
    # Adapters (concrete implementations of the domain ports).
    file_persistence = providers.Singleton(FilePostgresPersistenceService)
    file_storage = providers.Singleton(LocalFileStorageService, storage_dir=settings.storage_dir)
    authentication = providers.Singleton(HttpAuthenticationService, base_url=settings.auth_base_url)
    pdf_merger = providers.Singleton(PypdfMergerService)

    # Controllers.
    list_files_controller = providers.Singleton(
        ListFilesController,
        authentication=authentication,
        file_persistence=file_persistence,
    )
    create_file_controller = providers.Singleton(
        CreateFileController,
        authentication=authentication,
        file_persistence=file_persistence,
    )
    get_file_controller = providers.Singleton(
        GetFileController,
        authentication=authentication,
        file_persistence=file_persistence,
    )
    upload_content_controller = providers.Singleton(
        UploadFileContentController,
        authentication=authentication,
        file_persistence=file_persistence,
        file_storage=file_storage,
    )
    delete_file_controller = providers.Singleton(
        DeleteFileController,
        authentication=authentication,
        file_persistence=file_persistence,
        file_storage=file_storage,
    )
    merge_files_controller = providers.Singleton(
        MergeFilesController,
        authentication=authentication,
        file_persistence=file_persistence,
        file_storage=file_storage,
        pdf_merger=pdf_merger,
    )


container = FilesContainer()
