"""
models.py — SQLAlchemy ORM models for TaskFlow.

Tables
------
  users    — platform users; owner of one or more projects
  projects — a collection of tasks owned by a user
  tasks    — individual work items inside a project

Relationships
-------------
  User      1 ──< Project   (user.projects  / project.owner)
  Project   1 ──< Task      (project.tasks  / task.project)
"""

from __future__ import annotations

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from backend.database import Base


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------

class User(Base):
    __tablename__ = "users"
    __allow_unmapped__ = True

    id    = Column(Integer, primary_key=True, index=True)
    name  = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)

    # One user owns many projects
    projects: list[Project] = relationship(
        "Project",
        back_populates="owner",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:          # pragma: no cover
        return f"<User id={self.id} email={self.email!r}>"


# ---------------------------------------------------------------------------
# Project
# ---------------------------------------------------------------------------

class Project(Base):
    __tablename__ = "projects"
    __allow_unmapped__ = True

    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    owner_id    = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Many projects belong to one user
    owner: User = relationship("User", back_populates="projects")

    # One project contains many tasks
    tasks: list[Task] = relationship(
        "Task",
        back_populates="project",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:          # pragma: no cover
        return f"<Project id={self.id} name={self.name!r}>"


# ---------------------------------------------------------------------------
# Task
# ---------------------------------------------------------------------------

# Allowed priority values — mirrors the Pydantic enum in main.py
_PRIORITY_CHECK = CheckConstraint(
    "priority IN ('low', 'medium', 'high')",
    name="ck_tasks_priority",
)

# Allowed status values
_STATUS_CHECK = CheckConstraint(
    "status IN ('pending', 'in_progress', 'done')",
    name="ck_tasks_status",
)


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (_PRIORITY_CHECK, _STATUS_CHECK)
    __allow_unmapped__ = True 

    id         = Column(Integer, primary_key=True, index=True)
    title      = Column(String(512), nullable=False)
    priority   = Column(String(16), nullable=False, default="medium")
    status     = Column(String(32), nullable=False, default="pending")
    # due_date stored as plain text; may be a date string or a natural-language
    # phrase like "next friday" (as produced by the AI quick-add parser).
    due_date   = Column(String(128), nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)

    # Many tasks belong to one project
    project: Project = relationship("Project", back_populates="tasks")

    def __repr__(self) -> str:          # pragma: no cover
        return f"<Task id={self.id} title={self.title!r} priority={self.priority!r}>"
