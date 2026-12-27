from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeDocument


def create_document(db: Session, values: dict) -> KnowledgeDocument:
    document = KnowledgeDocument(**values)
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def update_document(db: Session, document: KnowledgeDocument, values: dict) -> KnowledgeDocument:
    for key, value in values.items():
        setattr(document, key, value)
    db.commit()
    db.refresh(document)
    return document


def get_document(db: Session, document_id: int) -> KnowledgeDocument | None:
    return db.get(KnowledgeDocument, document_id)


def list_documents(db: Session, uploader_id: int | None = None) -> list[KnowledgeDocument]:
    stmt = select(KnowledgeDocument).order_by(KnowledgeDocument.id.desc())
    if uploader_id is not None:
        stmt = stmt.where(KnowledgeDocument.uploader_id == uploader_id)
    return list(db.scalars(stmt).all())


def list_rebuildable_documents(db: Session) -> list[KnowledgeDocument]:
    return list(
        db.scalars(
            select(KnowledgeDocument)
            .where(KnowledgeDocument.status.in_(["stored", "ready", "failed", "processing"]))
            .order_by(KnowledgeDocument.id)
        ).all()
    )