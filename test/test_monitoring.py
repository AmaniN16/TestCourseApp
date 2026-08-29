"""Tests for the Bugzot monitoring subsystem (Deliverable 3)."""

import unittest

from enterprise_app.settings import ConfigurationInstance
from enterprise_app.domain_model import Course, CourseCategory, Learner
from enterprise_app.monitoring import Bugzot, EventCategory, EventSeverity
from enterprise_app.services import RegistrationEngine, RegistrationRequest


def _learner(i: int) -> Learner:
    return Learner(
        first_name=f"Learner{i}",
        last_name="Test",
        email=f"learner{i}@example.co.za",
        phone=f"082{i:07d}",
    )


class BugzotEventRecordingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bugzot = Bugzot(source="test")

    def test_records_event_with_context(self) -> None:
        event = self.bugzot.record_validation_error("bad email", learner="LNR-1", field="email")
        self.assertEqual(event.category, EventCategory.VALIDATION_ERROR)
        self.assertEqual(event.severity, EventSeverity.WARNING)
        self.assertEqual(event.context["field"], "email")
        self.assertEqual(len(self.bugzot.events), 1)

    def test_event_serialisation_and_formatting(self) -> None:
        event = self.bugzot.record_application_error("boom", code=500)
        d = event.as_dict()
        self.assertEqual(d["severity"], "ERROR")
        self.assertEqual(d["context"], {"code": 500})
        self.assertIn("boom", event.format_line())

    def test_category_and_severity_counts(self) -> None:
        self.bugzot.record_validation_error("a")
        self.bugzot.record_duplicate_registration("b")
        self.bugzot.record_capacity_error("c")
        self.bugzot.record_application_error("d")
        self.assertEqual(self.bugzot.category_counts()["validation_error"], 1)
        self.assertEqual(self.bugzot.severity_counts()["ERROR"], 1)
        self.assertEqual(self.bugzot.severity_counts()["WARNING"], 3)

    def test_events_by_category_filter(self) -> None:
        self.bugzot.record_capacity_error("full 1")
        self.bugzot.record_capacity_error("full 2")
        self.bugzot.record_application_error("err")
        caps = self.bugzot.events_by_category(EventCategory.CAPACITY_ERROR)
        self.assertEqual(len(caps), 2)


class BugzotPerformanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bugzot = Bugzot(source="test")

    def test_records_transaction_stats(self) -> None:
        self.bugzot.record_transaction("op", 10.0, outcome="ok")
        self.bugzot.record_transaction("op", 20.0, outcome="ok")
        self.bugzot.record_transaction("op", 30.0, is_error=True, outcome="fail")
        stats = self.bugzot.operation_stats()["op"]
        self.assertEqual(stats.count, 3)
        self.assertEqual(stats.errors, 1)
        self.assertAlmostEqual(stats.avg_time, 20.0)
        self.assertAlmostEqual(stats.min_time, 10.0)
        self.assertAlmostEqual(stats.max_time, 30.0)
        self.assertEqual(self.bugzot.outcome_counts(), {"ok": 2, "fail": 1})

    def test_measure_context_manager_times_and_counts_errors(self) -> None:
        with self.bugzot.measure("work", outcome="done"):
            sum(range(1000))
        with self.assertRaises(ValueError):
            with self.bugzot.measure("work"):
                raise ValueError("nope")
        stats = self.bugzot.operation_stats()["work"]
        self.assertEqual(stats.count, 2)
        self.assertEqual(stats.errors, 1)

    def test_reports_are_generated(self) -> None:
        self.bugzot.record_capacity_error("full")
        self.bugzot.record_transaction("op", 5.0, outcome="ok")
        self.assertIn("Event Log Report", self.bugzot.event_report())
        self.assertIn("Performance Report", self.bugzot.performance_report())


class RegistrationEngineMonitoringTests(unittest.TestCase):
    def setUp(self) -> None:
        ConfigurationInstance.reset()
        self.bugzot = Bugzot(source="engine")
        self.course = Course("DATA101", "Data", CourseCategory.SHORT_COURSE, capacity=2)
        self.engine = RegistrationEngine([self.course], monitor=self.bugzot)

    def tearDown(self) -> None:
        ConfigurationInstance.reset()

    def test_each_failure_mode_is_recorded(self) -> None:
        learners = [_learner(i) for i in range(1, 4)]  # 3 for 2 seats
        requests = [RegistrationRequest(lr, "DATA101") for lr in learners]
        requests.append(RegistrationRequest(learners[0], "DATA101"))   # duplicate
        requests.append(RegistrationRequest(learners[1], "NULL"))      # unknown
        inactive = _learner(99)
        inactive.deactivate_learner()
        requests.append(RegistrationRequest(inactive, "DATA101"))      # invalid

        self.engine.batch_process_requests(requests)

        counts = self.bugzot.category_counts()
        self.assertEqual(counts["capacity_error"], 1)
        self.assertEqual(counts["duplicate_registration"], 1)
        self.assertEqual(counts["unknown_course"], 1)
        self.assertEqual(counts["validation_error"], 1)

    def test_performance_recorded_for_every_request(self) -> None:
        requests = [RegistrationRequest(_learner(i), "DATA101") for i in range(1, 5)]
        self.engine.batch_process_requests(requests)
        stats = self.bugzot.operation_stats()["process_registration"]
        self.assertEqual(stats.count, 4)
        # 2 confirmed + 2 course_full
        self.assertEqual(self.bugzot.outcome_counts()["confirmed"], 2)
        self.assertEqual(self.bugzot.outcome_counts()["course_full"], 2)

    def test_monitoring_is_thread_safe_under_concurrency(self) -> None:
        rush = Course("RUSH", "Rush", CourseCategory.CERTIFICATION, capacity=5)
        engine = RegistrationEngine([rush], monitor=self.bugzot)
        requests = [RegistrationRequest(_learner(i), "RUSH") for i in range(1, 41)]
        engine.concurrently_process_request(requests, max_workers=16)
        stats = self.bugzot.operation_stats()["process_registration"]
        # No lost updates: every one of the 40 requests is accounted for.
        self.assertEqual(stats.count, 40)
        self.assertEqual(len(self.bugzot.events), 35)  # 40 - 5 confirmed

    def test_engine_without_monitor_records_nothing(self) -> None:
        engine = RegistrationEngine(
            [Course("X", "X", CourseCategory.SHORT_COURSE, capacity=5)]
        )
        result = engine.process_request(RegistrationRequest(_learner(1), "X"))
        self.assertTrue(result.success)  # still works, just unmonitored


if __name__ == "__main__":
    unittest.main()
