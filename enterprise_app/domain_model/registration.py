import uuid
from datetime import datetime
from enum import Enum

from .course import Course
from .learner import Learner

class RegistrationStatus(Enum):
    # Lifecycle state of a learner's enrolment in a course.
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"

class Registration:
    # Registration connects a Learner and a Course and owns the data that only makes sense for that pairing such as enrolment date and status.
    # Modelling this explicitly lets us track the state of each enrolment and attach assessments to it later.

    def __init__(self, learner: Learner, course: Course, registration_id: str | None = None):
        if not isinstance(learner, Learner):
            raise ValueError("learner must be a Learner instance")
        if not isinstance(course, Course):
            raise ValueError("course must be a Course instance")
        if not learner.is_active():
            raise ValueError(
                f"Cannot register inactive learner {learner.id}"
            )

        self.id = registration_id or f"REG-{uuid.uuid4().hex[:10].upper()}"
        self.learner = learner
        self.course = course
        self.status = RegistrationStatus.PENDING
        self.registered_at = datetime.now()

    def get_id(self):
        return self.id

    def get_learner(self):
        return self.learner

    def get_course(self):
        return self.course

    def get_status(self):
        return self.status

    def get_registered_at(self):
        return self.registered_at


    # Transitions between registration status
    def confirm(self):
        if self.status is not RegistrationStatus.PENDING:
            raise ValueError(
                f"Only pending registrations can be confirmed "
                f"(current: {self.status.value})"
            )
        self.status = RegistrationStatus.CONFIRMED

    def cancel(self):
        if self.status in (
            RegistrationStatus.COMPLETED,
            RegistrationStatus.CANCELLED
        ):
            raise ValueError(f"cannot cancel a {self.status.value} registration")

        self.status = RegistrationStatus.CANCELLED

    def complete(self):
        if self.status is not RegistrationStatus.CONFIRMED:
            raise ValueError(
                f"Only confirmed registrations can be completed "
                f"(current: {self.status.value})"
            )

    def __eq__(self, other):
        return isinstance(other, Registration) and other.id == self.id

    def __hash__(self):
        return hash(self.id)

    def __repr__(self):
        return(
            f"Registration(id={self.id!r}, learner={self.learner.get_id!r}, "
            f"course={self.course.get_code!r}, status={self.status.value!r})"
        )