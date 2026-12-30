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
            if self._key(obj) in self.rows or (
                isinstance(obj, User) and self._find_user_unlocked(obj.email)
            ):
                raise Duplicate
            self.rows[self._key(obj)] = obj
        return obj

    def _find_user_unlocked(self, email):
        return next((v for (m, _), v in self.rows.items() if m is User and v.email == email), None)

    def get(self, model, key):
        with self.lock:
            return self.rows.get((model, key))

    def _all(self, model):
        with self.lock:
            return [v for (m, _), v in list(self.rows.items()) if m is model]

    def find_user(self, email):
        with self.lock:
            return self._find_user_unlocked(email)

    def update_user_name(self, user_id, name):
        with self.lock:
            user = self.rows.get((User, user_id))
            if not user:
                return None
            user.name = name
            return user

    def update_user_password(self, user_id, password_hash):
        with self.lock:
            user = self.rows.get((User, user_id))
            if not user:
                return None
            user.password_hash = password_hash
            return user

    def list_sessions(self, user_id, limit=None, offset=0):
        rows = sorted(
            (s for s in self._all(PS) if s.user_id == user_id),
            key=lambda s: s.created_at,
            reverse=True,
        )
        return rows[offset : None if limit is None else offset + limit]

    def claim(self, session_id):
        with self.lock:
            s = self.rows.get((PS, session_id))
            if not s or s.status not in CLAIMABLE:
                return False
            s.status = "processing"
            return True

    def set_status(self, session_id, status):
        with self.lock:
            s = self.rows.get((PS, session_id))
            if s:
                s.status = status

    def save_feedback(self, feedback, status=None):
        """Upsert feedback payload safely and optionally update session status."""
        with self.lock:
            self.rows[(Feedback, feedback.session_id)] = feedback
            if status is not None:
                s = self.rows.get((PS, feedback.session_id))
                if s:
                    s.status = status

    def save_result(self, feedback):
        self.save_feedback(feedback, status="completed")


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

    def update_user_name(self, user_id, name):
        self.db.execute(update(User).where(User.id == user_id).values(name=name))
        self.db.commit()
        return self.db.get(User, user_id)

    def update_user_password(self, user_id, password_hash):
        self.db.execute(
            update(User).where(User.id == user_id).values(password_hash=password_hash)
        )
        self.db.commit()
        return self.db.get(User, user_id)

    def list_sessions(self, user_id, limit=None, offset=0):
        q = select(PS).where(PS.user_id == user_id).order_by(PS.created_at.desc())
        return list(self.db.scalars(q.limit(limit).offset(offset)))

    def claim(self, session_id):
        q = (
            update(PS)
            .where(PS.id == session_id, PS.status.in_(CLAIMABLE))
            .values(status="processing")
        )
        claimed = self.db.execute(q).rowcount == 1
        self.db.commit()
        return claimed

    def set_status(self, session_id, status):
        self.db.rollback()  # clear any failed transaction
        self.db.execute(update(PS).where(PS.id == session_id).values(status=status))
        self.db.commit()

    def save_feedback(self, feedback, status=None):
        """Upsert feedback payload and optionally update session status atomically."""
        try:
            self.db.merge(feedback)
            if status is not None:
                self.db.execute(
                    update(PS)
                    .where(PS.id == feedback.session_id)
                    .values(status=status)
                )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def save_result(self, feedback):
        self.save_feedback(feedback, status="completed")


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
