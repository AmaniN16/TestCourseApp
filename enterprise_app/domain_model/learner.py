from __future__ import annotations
import re
import uuid
from datetime import date, datetime
from enum import Enum

# Email and phone regex patterns
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_REGEX = re.compile(r"^(?:\+27|0)\d{9}$")

class LearnerStatus(Enum):
    # Status of a learner account
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"

class Learner:
    # A learner registers for courses, sit assessments, and raise support tickets.
    # The class owns the validation  of its own data so that an invalid learner 
    # can never be constructed (fail-fast principle).

    def __init__(self, first_name: str, last_name: str, email: str, phone: str, date_of_birth: date | None = None, learner_id: str | None = None):
        self.id= learner_id or f"LNR-{uuid.uuid4().hex[:10].upper()}"
        self._first_name = first_name
        self._last_name = last_name
        self._email = email
        self._phone = phone
        self.date_of_birth = date_of_birth
        self.status = LearnerStatus.ACTIVE
        self.created_at = datetime.now()


    def get_id(self):
        return self.id

    @property
    def first_name(self):
        return self._first_name

    @first_name.setter
    def first_name(self, value: str):
        self._first_name = self.require_non_empty(value, "first_name")

    @property
    def last_name(self):
        return self._last_name

    @last_name.setter
    def last_name(self, value: str):
        self._last_name = self.require_non_empty(value, "last_name")

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value: str):
        value = (value or "").strip().lower()
        if not EMAIL_REGEX.match(value):
            raise ValueError(f"Invalid email address: {value!r}")
        self._email = value

    @property
    def phone(self):
        return self._phone

    @phone.setter
    def phone(self, value: str):
        chars_to_scrub = " -()"
        cleaned = ""
        for c in chars_to_scrub:
            cleaned = value.replace(c, "")

        if not PHONE_REGEX.match(cleaned):
            raise ValueError(f"Invalid phone number: {value!r}")

        self._phone = cleaned

    def get_status(self):
        return self.status

    def get_created_at(self):
        return self.created_at

    # Learner behavior
    @property
    def full_name(self):
        return f"{self._first_name} {self._last_name}"

    def activate_learner(self):
        self.status = LearnerStatus.ACTIVE

    def deactivate_learner(self):
        self.status = LearnerStatus.INACTIVE

    def suspend_learner(self):
        self.status = LearnerStatus.SUSPENDED

    def is_active(self):
        return self.status is LearnerStatus.ACTIVE

    # Helper functions
    def require_non_empty(value: str, field: str):
        # Ensure that the value exists and is not whitespace
        if not value or not value.strip():
            raise ValueError(f"{field} must not be empty")
        return value.strip()

    def __eq__(self, other: object):
        return isinstance(other, Learner) and other.id == self.id

    def __hash__(self):
        return hash(self.id)

    def __repr__(self):
        return (
            f"Learner(id={self.id!r}, name={self.full_name!r}, "
            f"email={self._email!r}, status={self.status.value!r})"
        )