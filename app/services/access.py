from __future__ import annotations

from sqlalchemy.orm import Session, sessionmaker

from app.db.models import IdMember
from app.db.session import session_scope


class IdMembersService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._known_ids: set[int] = set()

    def is_present(self, member_id: int) -> bool:
        if member_id in self._known_ids:
            return True
        with session_scope(self._session_factory) as session:
            present = session.get(IdMember, member_id) is not None
        if present:
            self._known_ids.add(member_id)
        return present

    def save(self, member_id: int) -> None:
        with session_scope(self._session_factory) as session:
            if session.get(IdMember, member_id) is None:
                session.add(IdMember(id=member_id))
        self._known_ids.add(member_id)
