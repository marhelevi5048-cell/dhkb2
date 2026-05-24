from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# 以下导入仅供 Alembic autogenerate 使用，确保所有模型被发现
# 避免在运行时产生循环导入，通过 TYPE_CHECKING 保护
import importlib as _importlib

def _import_models() -> None:
    for _mod in [
        "app.models.file_object",
        "app.models.document",
        "app.models.parsing_task",
        "app.models.document_chunk",
        "app.models.knowledge_entity",
        "app.models.document_entity_mention",
        "app.models.knowledge_relation",
        "app.models.extraction_candidate",
    ]:
        _importlib.import_module(_mod)

_import_models()
