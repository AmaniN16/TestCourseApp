from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable
import traceback

from ..settings.configuration import ConfigurationInstance
from ..domain_model.course import Course
from ..domain_model.learner import Learner
from ..domain_model.registration import Registration
from ..monitoring import Bugzot, EventCategory, EventSeverity

class RegistrationOutcome(Enum):
    # The possible results of a single registration requesr
    CONFIRMED = "confirmed"
    DUPLICATE = "duplicate"
    COURSE_FULL = "course_full"
    UNKNOWN_COURSE = "unknown_course"
    INVALID_LEARNER = "invalid_learner"
    ERROR = "error"

@dataclass(frozen=True)
class RegistrationRequest:
    learner: Learner
    course_code: str

@dataclass(frozen=True)
class RegistrationResult:
    request: RegistrationRequest
    outcome: RegistrationOutcome
    message: str
    registration: Registration | None = None

    @property
    def success(self):
        return self.outcome is RegistrationOutcome.CONFIRMED

@dataclass
class RegistrationSummary:
    results: list[RegistrationResult] = field(default_factory=list)

    @property
    def total(self):
        return len(self.results)

    @property
    def successful(self):
        return [r for r in self.results if r.success]

    @property
    def failed(self):
        return [r for r in self.results if not r.success]

    def list_all_results(self):
        counts = {}
        for result in self.results:
            key = result.outcome.value
            counts[key] = counts.get(key, 0) + 1
        return counts

    def __str__(self):
        lines = [
            "Registration summary",
            "--------------------",
            f"Total processed: {self.total}",
            f"Successful: {len(self.successful)}",
            f"Unsuccessful: {len(self.failed)}",
            "By outcome:"
        ]

        for outcome, count in sorted(self.list_all_results().items()):
            lines.append(f" - {outcome:15}: {count}")
        return "\n".join(lines)

class RegistrationEngine:
    def __init__(self, courses: Iterable[Course], monitor: Bugzot | None = None):
        self._courses: dict[str, Course] = {}
        self._enrolled: dict[str, set[str]] = {}
        self._course_locks: dict[str, threading.Lock] = {}
        for course in courses:
            code = course.code
            self._courses[code] = course
            self._enrolled[code] = set()
            self._course_locks[code] = threading.Lock()

        self._registrations = {}
        self._registry_lock = threading.Lock()
        self._config = ConfigurationInstance()
        # Bugzot monitoring system
        self._monitor = monitor

    def enrolment_count(self, course_code: str):
        code = course_code.strip().upper()
        return len(self._enrolled.get(code, ()))

    @property
    def registrations(self):
        with self._registry_lock:
            return tuple(self._registrations.values())

    def process_request(self, request: RegistrationRequest):
        start = time.perf_counter()
        try:
            result = self._process_request(request)
        except Exception:
            result = RegistrationResult(request, RegistrationOutcome.ERROR, f"Unexpected error: {traceback.format_exc()}")
        elapsed_time = (time.perf_counter() - start) * 1000.0

        if self._monitor is not None:
            self._monitor.record_transaction(
                "process_registration",
                elapsed_time,
                result.outcome is RegistrationOutcome.ERROR,
                result.outcome.value
            )
            self._record_outcome_event(result)
        return result

    def _process_request(self, request: RegistrationRequest):
        code = request.course_code.strip().upper()

        # The course must exist
        course = self._courses.get(code)
        if course is None:
            return RegistrationResult(request, RegistrationOutcome.UNKNOWN_COURSE, f"No course with code {code!r}")

        # The learner must be active
        if not request.learner.is_active():
            return RegistrationResult(request, RegistrationOutcome.INVALID_LEARNER, f"Learner {request.learner.get_id()} is not active")

        # Allow concurent registration
        max_registrations = int(self._config.get("max_registrations_per_course"))
        cap = min(course.get_capacity(), max_registrations)
        with self._course_locks[code]:
            enrolled = self._enrolled[code]

            if request.learner.get_id() in enrolled:
                return RegistrationResult(request, RegistrationOutcome.DUPLICATE, f"Learner {request.learner.get_id()} already registered for {code}")

            if len(enrolled) >= cap:
                return RegistrationResult(request, RegistrationOutcome.COURSE_FULL, f"Course {code} is full ({cap} seats)")

            registration = Registration(request.learner, course)
            registration.confirm()
            enrolled.add(request.learner.get_id())

        with self._registry_lock:
            self._registrations[registration.get_id()] = registration

        return RegistrationResult(request, RegistrationOutcome.CONFIRMED, f"Registered {request.learner.get_id()} for {code}", registration)

    def batch_process_requests(self, requests: Iterable[RegistrationRequest]):
        return RegistrationSummary([self.process_request(r) for r in requests])

    def concurrently_process_request(self, requests: Iterable[RegistrationRequest], max_workers: int = 8):
        requests = list(requests)
        results: list[RegistrationResult] = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(self.process_request, r) for r in requests]
            for future in as_completed(futures):
                print(f"[{future.result().outcome.name}] Concurrent Learner {future.result().request.learner.get_id()}  :  {future.result().message}")
                results.append(future.result())

        return RegistrationSummary(results)

    def _record_outcome_event(self, result: RegistrationResult):
        assert self._monitor is not None
        outcome = result.outcome
        learner_id = result.request.learner.get_id()
        course = result.request.course_code

        if outcome is RegistrationOutcome.INVALID_LEARNER:
            self._monitor.record_validation_error(result.message, learner=learner_id, course=course)
        elif outcome is RegistrationOutcome.DUPLICATE:
            self._monitor.record_duplicate_registration(result.message, learner=learner_id, course=course)
        elif outcome is RegistrationOutcome.COURSE_FULL:
            self._monitor.record_capacity_error(result.message, learner=learner_id, course=course)
        elif outcome is RegistrationOutcome.UNKNOWN_COURSE:
            self._monitor.record_event(EventCategory.UNKNOWN_COURSE, EventSeverity.WARNING, result.message, learner=learner_id, course=course)
        elif outcome is RegistrationOutcome.ERROR:
            self._monitor.record_application_error(result.message, learner=learner_id, course=course)