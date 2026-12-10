from uuid import UUID

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_session
from src.review import service
from src.review.schemas import ReviewCreate, ReviewResponse

router = APIRouter(prefix="/api/v1", tags=["reviews"])


@router.post(
    "/reviews",
    response_model=ReviewResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_review(
    body: ReviewCreate,
    session: AsyncSession = Depends(get_session),
    idempotency_key: UUID = Header(..., alias="Idempotency-Key"),
) -> ReviewResponse:
    review = await service.create_review(
        session,
        doctor_id=body.doctor_id,
        author_name=body.author_name,
        rating=body.rating,
        text=body.text,
        idempotency_key=idempotency_key,
    )
    return ReviewResponse.from_review(review)


@router.get(
    "/doctors/{doctor_id}/reviews",
    response_model=list[ReviewResponse],
)
async def list_doctor_reviews(
    doctor_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> list[ReviewResponse]:
    reviews = await service.list_by_doctor(session, doctor_id)
    return [ReviewResponse.from_review(review) for review in reviews]
