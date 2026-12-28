"""Module to retrieve data from LabTracks using session object"""

import logging
import time
from typing import List, Union

from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import aliased
from sqlmodel import Session, select

from aind_labtracks_service_server.models import (
    AcucProtocol,
    AnimalsCommon,
    Groups,
    Species,
    Subject,
    Task,
    TaskSet,
    TaskSetObject,
    TaskType,
)

# Seconds to wait before each retry after a lost connection. The 7 s total
# covers a database restarting after being idle.
RETRY_DELAYS = (1, 2, 4)


class SessionHandler:
    """Handle session object to get data"""

    def __init__(self, session: Session):
        """Class constructor"""
        self.session = session

    def _exec_all(self, statement) -> list:
        """
        Run a statement and return all rows. If the connection is lost,
        retry on a new connection after each delay in RETRY_DELAYS.
        """
        for delay in RETRY_DELAYS:
            try:
                return self.session.exec(statement=statement).all()
            except DBAPIError as e:
                if not e.connection_invalidated:
                    raise
                logging.warning(
                    f"Retrying LabTracks query in {delay}s on new "
                    f"connection: {e}"
                )
                self.session.rollback()
                time.sleep(delay)
        return self.session.exec(statement=statement).all()

    def get_subject_view(self, subject_id: Union[str, int]) -> List[Subject]:
        """
        Get a subject view from LabTracks by joining several tables.
        Parameters
        ----------
        subject_id : Union[str, int]
          ID of mouse to pull information about.

        Returns
        -------
        List[Subject]
          List of Subject models. If more than one row is returned, then this
          is likely due to an error with data entry into LabTracks.

        """
        subject_id = int(subject_id)
        ac = aliased(AnimalsCommon, name="ac")
        p = aliased(AnimalsCommon, name="p")
        m = aliased(AnimalsCommon, name="m")
        g = aliased(Groups, name="g")
        gm = aliased(Groups, name="gm")
        s = aliased(Species, name="s")
        ap = aliased(AcucProtocol, name="ap")
        # PyCharm raises warnings about the usage of the .label method
        # noinspection PyUnresolvedReferences
        statement = (
            select(
                ac.id,
                ac.class_values,
                ac.sex,
                ac.birth_date,
                ac.death_date,
                s.species_name,
                ac.cage_id,
                ac.room_id,
                ac.paternal_index.label("paternal_id"),
                p.class_values.label("paternal_class_values"),
                ac.maternal_index.label("maternal_id"),
                m.class_values.label("maternal_class_values"),
                g.group_name,
                gm.group_description.label("group_description"),
                ap.protocol_number,
                ap.protocol_title,
            )
            .where(ac.id == subject_id)
            .outerjoin(s, ac.species_id == s.id)
            .outerjoin(p, ac.paternal_index == p.id)
            .outerjoin(m, ac.maternal_index == m.id)
            .outerjoin(g, ac.group_id == g.id)
            .outerjoin(gm, m.group_id == gm.id)
            .outerjoin(ap, ac.acuc_link_id == ap.link_index)
        )
        results = self._exec_all(statement)
        subject_models = [Subject.model_validate(r) for r in results]
        return subject_models

    def get_subject_view_by_protocol(
        self, protocol_number: Union[str, int]
    ) -> List[Subject]:
        """
        Get a subject view from LabTracks by joining several tables.
        Parameters
        ----------
        protocol_number : Union[str, int]
          Protocol Number to pull mouse information about.

        Returns
        -------
        List[Subject]
          List of Subject models. If more than one row is returned, then this
          is likely due to an error with data entry into LabTracks.

        """
        protocol_num = str(protocol_number)
        ac = aliased(AnimalsCommon, name="ac")
        p = aliased(AnimalsCommon, name="p")
        m = aliased(AnimalsCommon, name="m")
        g = aliased(Groups, name="g")
        gm = aliased(Groups, name="gm")
        s = aliased(Species, name="s")
        ap = aliased(AcucProtocol, name="ap")
        # PyCharm raises warnings about the usage of the .label method
        # noinspection PyUnresolvedReferences
        statement = (
            select(
                ac.id,
                ac.class_values,
                ac.sex,
                ac.birth_date,
                ac.death_date,
                s.species_name,
                ac.cage_id,
                ac.room_id,
                ac.paternal_index.label("paternal_id"),
                p.class_values.label("paternal_class_values"),
                ac.maternal_index.label("maternal_id"),
                m.class_values.label("maternal_class_values"),
                g.group_name,
                gm.group_description.label("group_description"),
                ap.protocol_number,
                ap.protocol_title,
            )
            .where(ap.protocol_number == protocol_num)
            .outerjoin(s, ac.species_id == s.id)
            .outerjoin(p, ac.paternal_index == p.id)
            .outerjoin(m, ac.maternal_index == m.id)
            .outerjoin(g, ac.group_id == g.id)
            .outerjoin(gm, m.group_id == gm.id)
            .outerjoin(ap, ac.acuc_link_id == ap.link_index)
        )
        results = self._exec_all(statement)
        subject_models = [Subject.model_validate(r) for r in results]
        return subject_models

    def get_task_view(self, subject_id: Union[str, int]) -> List[Task]:
        """
        Get a task view from LabTracks by joining several tables.
        Tasks include cage prep, non-surgical procedures, breeding, etc.
        Parameters
        ----------
        subject_id : Union[str, int]
          ID of mouse to pull information about.

        Returns
        -------
        List[Task]
          List of Task models. More than one row can be returned.

        """
        subject_id = int(subject_id)
        ts = aliased(TaskSet, name="ts")
        tso = aliased(TaskSetObject, name="tso")
        tt = aliased(TaskType, name="tt")
        ap = aliased(AcucProtocol, name="ap")
        ac = aliased(AnimalsCommon, name="ac")
        statement = (
            select(
                ts.id,
                tt.type_name,
                ts.date_start,
                ts.date_end,
                ts.investigator_id,
                ts.task_description,
                tso.task_object,
                ap.protocol_number,
                ap.protocol_title,
                ts.task_status,
            )
            .where(ac.id == subject_id)
            .join(tso, ts.id == tso.task_id)
            .join(ac, ac.id == tso.task_object)
            .join(tt, ts.task_type_id == tt.id)
            .join(ap, ts.acuc_link_id == ap.link_index)
        )
        results = self._exec_all(statement)
        task_models = [Task.model_validate(r) for r in results]
        return task_models
