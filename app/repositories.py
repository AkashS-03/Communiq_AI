from functools import lru_cache
from threading import Lock
from sqlalchemy import create_engine, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from .config import get_settings
from .models import Feedback, PracticeSession as PS, RevokedToken, User

CLAIMABLE = ("created", "failed")

class Duplicate(Exception):
    pass

class MemoryRepo:
    def __init__(self):
        self.rows, self.lock = {}, Lock()

    def _key(self, obj):
        return type(obj), getattr(obj, "id", None) or getattr(obj, "session_id", None) or obj.jti

    def add(self, obj):
        with self.lock:
            if self._key(obj) in self.rows or (isinstance(obj, User) and self.find_user(obj.email)):
                raise Duplicate
            self.rows[self._key(obj)] = obj
        return obj

    def get(self, model, key):
        return self.rows.get((model, key))

    def _all(self, model):
        return [v for (m, _), v in list(self.rows.items()) if m is model]

    def find_user(self, email):
        return next((u for u in self._all(User) if u.email == email), None)

    def list_sessions(self, user_id, limit=None, offset=0):
        rows = sorted((s for s in self._all(PS) if s.user_id == user_id),
                      key=lambda s: s.created_at, reverse=True)
        return rows[offset:None if limit is None else offset + limit]

    def claim(self, session_id):
        with self.lock:
            s = self.get(PS, session_id)
            if s.status not in CLAIMABLE:
                return False
            s.status = "processing"
            return True

    def set_status(self, session_id, status):
        self.get(PS, session_id).status = status

    def save_result(self, feedback):
        self.add(feedback)
        self.set_status(feedback.session_id, "completed")

class SqlRepo:
    def __init__(self, db: Session):
        self.db = db

    def add(self, obj):
        try:
            self.db.add(obj)
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise Duplicate
        return obj

    def get(self, model, key):
        return self.db.get(model, key)

    def find_user(self, email):
        return self.db.scalar(select(User).where(User.email == email))

    def list_sessions(self, user_id, limit=None, offset=0):
        q = select(PS).where(PS.user_id == user_id).order_by(PS.created_at.desc())
        return list(self.db.scalars(q.limit(limit).offset(offset)))

    def claim(self, session_id):
        q = update(PS).where(PS.id == session_id, PS.status.in_(CLAIMABLE)).values(status="processing")
        claimed = self.db.execute(q).rowcount == 1
        self.db.commit()
        return claimed

    def set_status(self, session_id, status):
        self.db.rollback()  # clear any failed transaction
        self.db.execute(update(PS).where(PS.id == session_id).values(status=status))
        self.db.commit()

    def save_result(self, feedback):
        self.db.add(feedback)
        self.db.execute(update(PS).where(PS.id == feedback.session_id).values(status="completed"))
        self.db.commit()

memory = MemoryRepo()

@lru_cache
def session_factory():
    engine = create_engine(get_settings().database_url, pool_pre_ping=True)
    return sessionmaker(engine, expire_on_commit=False)

def get_repo():
    if not get_settings().database_url:
        yield memory
        return
    with session_factory()() as db:
        yield SqlRepo(db)
