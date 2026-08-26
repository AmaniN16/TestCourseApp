from __future__ import annotations
import uuid
from enum import Enum

class CourseCategory(Enum):
    # Different categories of classes the organisation offers
    CERTIFICATION = "certification"
    SHORT_COURSE = "short_course"
    CORPORATE = "corporate"

class Course:
    # A programme learners can enrol on.
    # Each course carries the metadata required for enrolment decisions: capacity, price, and category.
    # Capacity lives here so courses do not exceed their capacity limit and can be reused
    # by the registration flow.

    def __init__(
            self, 
            code: str, 
            title: str, 
            category: CourseCategory, 
            capacity: int, 
            price: float = 0.0, 
            duration_weeks: int = 1, 
            description: str = "", 
            course_id: str | None = None):
        self.id = course_id or f"CRS-{uuid.uuid4().hex[:8].upper()}"
        self.code = code
        self._title = title
        self.category = category
        self.capacity = capacity
        self.price = price
        self.duration_weeks = duration_weeks
        self.description = description

    def get_id(self):
        return self.id

    def get_code(self):
        return self.code

    def set_code(self, value: str):
        if not value or not value.strip():
            raise ValueError("Course code must not be empty")
        self.code = value.strip().upper()

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        if not value or not value.strip():
            raise ValueError("Course title must not be empty")
        self._title = value.strip()

    def get_category(self):
        return self.category

    def set_category(self, value: CourseCategory):
        if not isinstance(value, CourseCategory):
            raise ValueError("Course category must be a valid category")
        self.category = value

    def get_capacity(self):
        return self.capacity

    def set_capacity(self, value: int):
        if not isinstance(value, int) or value <= 0:
            raise ValueError("Course capacity must be a valid number")

    def get_price(self):
        return self.price

    def set_price(self, value: float):
        if not isinstance(value, int) or not isinstance(value, float) or value <= 0:
            raise ValueError("Course price must be a valid number")
        self.price = float(value)

    def get_duration_weeks(self):
        return self.duration_weeks

    def set_duration_weeks(self, value: int):
        if not isinstance(value, int) or value <= 0:
            raise ValueError("Course duration must be a valid number")

    # Course evaluation
    def has_available_seats(self, current_enrolment: int):
        return current_enrolment < self.capacity

    def seats_remaining(self, current_enrolment: int):
        # If self.capacity - current_enrollment is less than 0, return 0
        return max(0, self.capacity - current_enrolment)

    def __eq__(self, other: object):
        return isinstance(other, Course) and other.id == self.id

    def __hash__(self):
        return hash(self.id)

    def __repr__(self):
        return (
            f"Course(id={self.id!r}, code={self.code!r},"
            f"title={self.title!r}, category={self.category.value!r}, "
            f"capacity={self.capacity})"
        )
