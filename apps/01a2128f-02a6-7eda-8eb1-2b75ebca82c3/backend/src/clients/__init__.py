from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .anthropic_client import (
        create_anthropic_message,
        get_anthropic_client,
        get_anthropic_model,
        get_anthropic_runtime_config,
    )
    from .embedding_client import (
        embed_document,
        embed_query,
        get_embedding_runtime_config,
    )
    from .generation_client import GenerationResponse, GenerationToolCall, generate
    from .storage_client import (
        delete_file,
        file_exists,
        open_file,
        save_file,
    )
    from .transcription_client import transcribe

# Each client module imports its cloud SDKs when it loads, which takes seconds
# on a cold start, so a module loads only when one of its names is first used.
# Importing any module of this package, such as the database setup, then costs
# nothing for clients the app never calls.
_EXPORT_MODULES: dict[str, str] = {
    "GenerationResponse": "generation_client",
    "GenerationToolCall": "generation_client",
    "create_anthropic_message": "anthropic_client",
    "delete_file": "storage_client",
    "embed_document": "embedding_client",
    "embed_query": "embedding_client",
    "file_exists": "storage_client",
    "generate": "generation_client",
    "get_anthropic_client": "anthropic_client",
    "get_anthropic_model": "anthropic_client",
    "get_anthropic_runtime_config": "anthropic_client",
    "get_embedding_runtime_config": "embedding_client",
    "open_file": "storage_client",
    "save_file": "storage_client",
    "transcribe": "transcription_client",
}
_CLIENT_MODULES = frozenset(_EXPORT_MODULES.values())

__all__: list[str] = [
    "GenerationResponse",
    "GenerationToolCall",
    "create_anthropic_message",
    "delete_file",
    "embed_document",
    "embed_query",
    "file_exists",
    "generate",
    "get_anthropic_client",
    "get_anthropic_model",
    "get_anthropic_runtime_config",
    "get_embedding_runtime_config",
    "open_file",
    "save_file",
    "transcribe",
]


def __getattr__(name: str) -> object:
    if name in _CLIENT_MODULES:
        return import_module(f".{name}", __name__)
    module_name = _EXPORT_MODULES.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(f".{module_name}", __name__), name)
    globals()[name] = value
    return value
