from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.review.models import ReviewModel
from src.review.schemas import Review


def _to_schema(row: ReviewModel) -> Review:
    return Review(
        id=row.id,
        doctor_id=row.doctor_id,
        author_name=row.author_name,
        rating=row.rating,
        text=row.text,
        created_at=row.created_at,
        idempotency_key=row.idempotency_key,
    )


async def get_by_idempotency_key(
    session: AsyncSession,
    key: UUID,
) -> Review | None:
    result = await session.execute(
        select(ReviewModel).where(ReviewModel.idempotency_key == key)
    )
    row = result.scalar_one_or_none()
    if row is None:
        return None
    return _to_schema(row)


async def create_review(
    session: AsyncSession,
    *,
    doctor_id: UUID,
    author_name: str,
    rating: int,
    text: str,
    idempotency_key: UUID,
) -> Review:
    existing = await get_by_idempotency_key(session, idempotency_key)
    if existing is not None:
        return existing

    review = Review.create(
        doctor_id=doctor_id,
        author_name=author_name,
        rating=rating,
        text=text,
        idempotency_key=idempotency_key,
    )
    row = ReviewModel(
        id=review.id,
        doctor_id=review.doctor_id,
        author_name=review.author_name,
        rating=review.rating,
        text=review.text,
        created_at=review.created_at,
        idempotency_key=review.idempotency_key,
    )
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        existing = await get_by_idempotency_key(session, idempotency_key)
        if existing is not None:
            return existing
        raise
    return review


async def list_by_doctor(
    session: AsyncSession,
    doctor_id: UUID,
) -> list[Review]:
    result = await session.execute(
        select(ReviewModel)
        .where(ReviewModel.doctor_id == doctor_id)
        .order_by(ReviewModel.created_at.desc())
    )
    rows = result.scalars().all()
    return [_to_schema(row) for row in rows]
