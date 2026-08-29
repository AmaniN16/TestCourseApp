"""Unit tests for the registration engine (Deliverable 2)."""

import unittest

from enterprise_app.domain_model import Course, CourseCategory, Learner
from enterprise_app.services import (
    RegistrationEngine,
    RegistrationOutcome,
    RegistrationRequest,
)


def make_course(capacity: int = 5) -> Course:
    return Course("TST101", "Test Course", CourseCategory.SHORT_COURSE, capacity)


def make_learners(n: int) -> list[Learner]:
    return [
        Learner(f"First{i}", "Last", f"learner{i}@example.co.za", f"082{i:07d}")
        for i in range(1, n + 1)
    ]


class TestRegistrationEngine(unittest.TestCase):
    def test_processes_ten_requests(self):
        engine = RegistrationEngine([make_course(capacity=10)])
        requests = [RegistrationRequest(lr, "TST101") for lr in make_learners(10)]
        summary = engine.batch_process_requests(requests)
        self.assertEqual(summary.total, 10)
        self.assertEqual(len(summary.successful), 10)

    def test_prevents_duplicate(self):
        engine = RegistrationEngine([make_course()])
        learner = make_learners(1)[0]
        first = engine.process_request(RegistrationRequest(learner, "TST101"))
        second = engine.process_request(RegistrationRequest(learner, "TST101"))
        self.assertTrue(first.success)
        self.assertEqual(second.outcome, RegistrationOutcome.DUPLICATE)

    def test_enforces_capacity(self):
        engine = RegistrationEngine([make_course(capacity=3)])
        requests = [RegistrationRequest(lr, "TST101") for lr in make_learners(5)]
        summary = engine.batch_process_requests(requests)
        self.assertEqual(len(summary.successful), 3)
        self.assertEqual(engine.enrolment_count("TST101"), 3)

    def test_unknown_course(self):
        engine = RegistrationEngine([make_course()])
        result = engine.process_request(RegistrationRequest(make_learners(1)[0], "GHOST"))
        self.assertEqual(result.outcome, RegistrationOutcome.UNKNOWN_COURSE)

    def test_inactive_learner_rejected(self):
        engine = RegistrationEngine([make_course()])
        learner = make_learners(1)[0]
        learner.deactivate_learner()
        result = engine.process_request(RegistrationRequest(learner, "TST101"))
        self.assertEqual(result.outcome, RegistrationOutcome.INVALID_LEARNER)

    def test_concurrent_processing_preserves_integrity(self):
        # 100 learners, 5 seats, processed concurrently.
        engine = RegistrationEngine([make_course(capacity=5)])
        requests = [RegistrationRequest(lr, "TST101") for lr in make_learners(100)]
        summary = engine.concurrently_process_request(requests, max_workers=16)

        self.assertEqual(summary.total, 100)
        self.assertEqual(len(summary.successful), 5)          # never over-fills
        self.assertEqual(engine.enrolment_count("TST101"), 5)
        # No learner registered twice.
        ids = [r.registration.learner.id for r in summary.successful]
        self.assertEqual(len(ids), len(set(ids)))

    def test_concurrent_duplicate_protection(self):
        # The SAME learner submitted 50 times concurrently -> at most one wins.
        engine = RegistrationEngine([make_course(capacity=10)])
        learner = make_learners(1)[0]
        requests = [RegistrationRequest(learner, "TST101") for _ in range(50)]
        summary = engine.concurrently_process_request(requests, max_workers=16)
        self.assertEqual(len(summary.successful), 1)
        self.assertEqual(engine.enrolment_count("TST101"), 1)


if __name__ == "__main__":
    unittest.main()
