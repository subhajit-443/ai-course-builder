from datetime import datetime
from typing import List, Optional, Any
# pyrefly: ignore [missing-import]
from sqlmodel import SQLModel, Field, Relationship, Column, JSON


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True, nullable=False)
    hashed_password: str = Field(nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    courses: List["Course"] = Relationship(back_populates="user")


class Course(SQLModel, table=True):
    __tablename__ = "courses"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True, nullable=False)
    title: str = Field(nullable=False)
    description: str = Field(nullable=False)
    target_audience: str = Field(nullable=False)
    difficulty_level: str = Field(nullable=False)  # Beginner, Intermediate, Advanced
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    user: Optional[User] = Relationship(back_populates="courses")
    modules: List["Module"] = Relationship(
        back_populates="course",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class Module(SQLModel, table=True):
    __tablename__ = "modules"

    id: Optional[int] = Field(default=None, primary_key=True)
    course_id: int = Field(foreign_key="courses.id", index=True, nullable=False)
    title: str = Field(nullable=False)
    summary: str = Field(nullable=False)
    order_index: int = Field(default=0, nullable=False)

    # Relationships
    course: Optional[Course] = Relationship(back_populates="modules")
    lessons: List["Lesson"] = Relationship(
        back_populates="module",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    quizzes: List["Quiz"] = Relationship(
        back_populates="module",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class Lesson(SQLModel, table=True):
    __tablename__ = "lessons"

    id: Optional[int] = Field(default=None, primary_key=True)
    module_id: int = Field(foreign_key="modules.id", index=True, nullable=False)
    title: str = Field(nullable=False)
    learning_objective: str = Field(nullable=False)
    content_markdown: str = Field(default="", nullable=False)
    order_index: int = Field(default=0, nullable=False)
    is_generated: bool = Field(default=False, nullable=False)

    # Relationships
    module: Optional[Module] = Relationship(back_populates="lessons")


class Quiz(SQLModel, table=True):
    __tablename__ = "quizzes"

    id: Optional[int] = Field(default=None, primary_key=True)
    module_id: int = Field(foreign_key="modules.id", index=True, nullable=False)
    question: str = Field(nullable=False)
    options: List[str] = Field(default=[], sa_column=Column(JSON))
    correct_answer: str = Field(nullable=False)
    explanation: str = Field(nullable=False)

    # Relationships
    module: Optional[Module] = Relationship(back_populates="quizzes")
