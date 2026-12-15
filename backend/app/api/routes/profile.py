from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import Session
from app.core.auth import AgentAuth, ReaderAuth
from app.models import User
from app.models.base import utcnow
from app.schemas.user import ProfileIn, ProfileOut

router = APIRouter(prefix="/api/profile", tags=["profile"])


async def _first_user(session: Session) -> User | None:
    return await session.scalar(select(User).order_by(User.id).limit(1))


@router.get("", response_model=ProfileOut, dependencies=[ReaderAuth])
async def get_profile(session: Session) -> User:
    """What Hermes matches leads against: target countries, remote preference, salary floor, stack."""
    user = await _first_user(session)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No profile yet: PUT /api/profile first")
    return user


@router.put("", response_model=ProfileOut, dependencies=[AgentAuth])
async def put_profile(data: ProfileIn, session: Session) -> User:
    user = await _first_user(session)
    if user is None:
        user = User(created_at=utcnow())
        session.add(user)
    for name, value in data.model_dump().items():
        setattr(user, name, value)
    await session.commit()
    return user
