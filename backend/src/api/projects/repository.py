"""Projektien tallennus ja haku."""

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.projects.models import Project
from api.projects.schemas import ProjectCreate, ProjectUpdate


class DuplicateKeyError(Exception):
    """Projektin tunniste on jo käytössä."""


def create_project(session: Session, data: ProjectCreate) -> Project:
    project = Project(key=data.key, name=data.name, description=data.description)
    session.add(project)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise DuplicateKeyError(data.key) from error
    session.refresh(project)
    return project


def list_projects(session: Session, *, include_archived: bool = False) -> Sequence[Project]:
    """Projektit nimen mukaan aakkosjärjestyksessä kirjainkoosta riippumatta."""
    query = select(Project).order_by(func.lower(Project.name), Project.key)
    if not include_archived:
        query = query.where(Project.archived_at.is_(None))
    return session.scalars(query).all()


def get_project(session: Session, key: str) -> Project | None:
    return session.scalars(select(Project).where(Project.key == key)).one_or_none()


def update_project(session: Session, project: Project, data: ProjectUpdate) -> Project:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    session.commit()
    session.refresh(project)
    return project


def set_archived(session: Session, project: Project, archived: bool) -> Project:
    """Arkistoi tai palauttaa. Uudelleenarkistointi säilyttää alkuperäisen ajankohdan."""
    if archived and project.archived_at is None:
        project.archived_at = session.scalar(select(func.clock_timestamp()))
    elif not archived:
        project.archived_at = None
    session.commit()
    session.refresh(project)
    return project
