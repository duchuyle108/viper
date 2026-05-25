from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
)

from sqlalchemy.orm import (
    declarative_base,
    sessionmaker,
)

from passlib.hash import bcrypt

DATABASE_URL = "sqlite:///./app/data/hmi.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)

    username = Column(
        String,
        unique=True,
        nullable=False,
    )

    password_hash = Column(
        String,
        nullable=False,
    )


def init_db() -> None:
    Base.metadata.create_all(engine)

    db = SessionLocal()

    try:
        existing = db.query(User).filter_by(username="admin").first()

        if existing is None:
            user = User(
                username="admin",
                password_hash=bcrypt.hash("admin"),
            )

            db.add(user)
            db.commit()

    finally:
        db.close()


def verify_user(
    username: str,
    password: str,
) -> bool:
    db = SessionLocal()

    try:
        user = db.query(User).filter_by(username=username).first()

        if user is None:
            return False

        return bcrypt.verify(
            password,
            user.password_hash,
        )

    finally:
        db.close()