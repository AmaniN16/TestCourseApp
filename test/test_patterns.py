"""Unit tests for the Singleton, Factory and Strategy patterns."""

import threading
import unittest

from enterprise_app.settings import ConfigurationInstance
from enterprise_app.domain_model import (
    AssessmentType,
    Course,
    CourseCategory,
    Learner,
    Registration,
    Assessment,
)
from enterprise_app.domain_model.support_ticket import (
    TicketCategory,
    BillingTicket,
    TechnicalTicket,
)
from enterprise_app.patterns import (
    TicketFactory,
    HighestScoreStrategy,
    AverageScoreStrategy,
    PassFailStrategy,
)


def make_learner() -> Learner:
    return Learner("Thandi", "Mokoena", "thandi@example.co.za", "0821234567")


class TestSingleton(unittest.TestCase):
    def setUp(self):
        ConfigurationInstance.reset()

    def tearDown(self):
        ConfigurationInstance.reset()

    def test_single_instance(self):
        self.assertIs(ConfigurationInstance(), ConfigurationInstance())

    def test_shared_state(self):
        ConfigurationInstance().set("pass_mark", 65.0)
        self.assertEqual(ConfigurationInstance().get("pass_mark"), 65.0)

    def test_grade_boundaries(self):
        cfg = ConfigurationInstance()
        self.assertEqual(cfg.get_grade(85), "A")
        self.assertEqual(cfg.get_grade(55), "D")
        self.assertEqual(cfg.get_grade(20), "F")

    def test_thread_safe_single_instance(self):
        ConfigurationInstance.reset()
        instances = []

        def grab():
            instances.append(ConfigurationInstance())

        threads = [threading.Thread(target=grab) for _ in range(50)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(set(id(i) for i in instances)), 1)


class TestFactory(unittest.TestCase):
    def setUp(self):
        self.learner = make_learner()

    def test_creates_correct_subclasses(self):
        tech = TicketFactory.create(TicketCategory.TECHNICAL, self.learner, "s")
        bill = TicketFactory.create("billing", self.learner, "s")
        self.assertIsInstance(tech, TechnicalTicket)
        self.assertIsInstance(bill, BillingTicket)

    def test_type_specific_policy(self):
        tech = TicketFactory.create(TicketCategory.TECHNICAL, self.learner, "s")
        self.assertEqual(tech.sla_hours, 8)
        self.assertEqual(tech.assigned_team, "Technical Support")

    def test_unknown_type_rejected(self):
        with self.assertRaises(ValueError):
            TicketFactory.create("nope", self.learner, "s")


class TestStrategy(unittest.TestCase):
    def setUp(self):
        ConfigurationInstance.reset()
        reg = Registration(make_learner(), Course("C1", "T", CourseCategory.SHORT_COURSE, 10))
        self.assessment = Assessment(reg, AssessmentType.EXAM, max_score=100)
        for score in (40, 80, 60):
            self.assessment.record_attempt(score)

    def tearDown(self):
        ConfigurationInstance.reset()

    def test_highest(self):
        result = self.assessment.grade(HighestScoreStrategy())
        self.assertEqual(result.final_score, 80.0)
        self.assertTrue(result.passed)

    def test_average(self):
        result = self.assessment.grade(AverageScoreStrategy())
        self.assertEqual(result.final_score, 60.0)

    def test_pass_fail_grade_letter(self):
        result = self.assessment.grade(PassFailStrategy())
        self.assertIn(result.grade, ("P", "F"))
        self.assertEqual(result.grade, "P")  # best attempt 80 >= 50


if __name__ == "__main__":
    unittest.main()
