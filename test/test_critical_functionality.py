import unittest

from enterprise_app.settings import ConfigurationInstance
from enterprise_app.domain_model import (
    Assessment,
    AssessmentType,
    Course,
    CourseCategory,
    Learner,
    Registration,
    RegistrationStatus,
)
from enterprise_app.patterns import (
    AverageScoreStrategy,
    HighestScoreStrategy,
    PassFailStrategy
)
from enterprise_app.services import (
    RegistrationEngine,
    RegistrationOutcome,
    RegistrationRequest,
)


def make_learner(i: int = 1) -> Learner:
    return Learner(f"First{i}", "Last", f"learner{i}@example.co.za", f"082{i:07d}")


def make_course(capacity: int = 5, code: str = "TST101") -> Course:
    return Course(code, "Test Course", CourseCategory.SHORT_COURSE, capacity)

class TestRegistrationProcessing(unittest.TestCase):
    def test_confirmed_result_carries_a_registration(self):
        engine = RegistrationEngine([make_course()])
        result = engine.process_request(RegistrationRequest(make_learner(), "TST101"))
        self.assertEqual(result.outcome, RegistrationOutcome.CONFIRMED)
        self.assertIsNotNone(result.registration)
        self.assertEqual(
            result.registration.get_status(), RegistrationStatus.CONFIRMED
        )
        self.assertTrue(result.success)

    def test_course_code_is_normalised(self):
        # A lower-case / padded code must still resolve to the course.
        engine = RegistrationEngine([make_course()])
        result = engine.process_request(RegistrationRequest(make_learner(), "  tst101 "))
        self.assertTrue(result.success)
        self.assertEqual(engine.enrolment_count("tst101"), 1)

    def test_summary_breakdown_totals(self):
        engine = RegistrationEngine([make_course(capacity=2)])
        requests = [RegistrationRequest(make_learner(i), "TST101") for i in range(1, 5)]
        summary = engine.batch_process_requests(requests)
        self.assertEqual(summary.total, 4)
        self.assertEqual(len(summary.successful), 2)
        self.assertEqual(len(summary.failed), 2)

    def test_independent_courses_tracked_separately(self):
        engine = RegistrationEngine([make_course(code="AAA"), make_course(code="BBB")])
        learner = make_learner()
        self.assertTrue(engine.process_request(RegistrationRequest(learner, "AAA")).success)
        # Same learner on a *different* course is not a duplicate.
        self.assertTrue(engine.process_request(RegistrationRequest(learner, "BBB")).success)
        self.assertEqual(engine.enrolment_count("AAA"), 1)
        self.assertEqual(engine.enrolment_count("BBB"), 1)

class TestBusinessRuleEnforcement(unittest.TestCase):
    def setUp(self):
        ConfigurationInstance.reset()

    def tearDown(self):
        ConfigurationInstance.reset()

    def test_config_cap_overrides_larger_course_capacity(self):
        # Course seats 10, but policy caps registrations at 3 -> cap wins.
        ConfigurationInstance().set("max_registrations_per_course", 3)
        engine = RegistrationEngine([make_course(capacity=10)])
        requests = [RegistrationRequest(make_learner(i), "TST101") for i in range(1, 6)]
        summary = engine.batch_process_requests(requests)
        self.assertEqual(len(summary.successful), 3)
        self.assertEqual(len(summary.failed), 2)

    def test_duplicate_is_rejected_not_counted_as_enrolment(self):
        engine = RegistrationEngine([make_course()])
        learner = make_learner()
        engine.process_request(RegistrationRequest(learner, "TST101"))
        dup = engine.process_request(RegistrationRequest(learner, "TST101"))
        self.assertEqual(dup.outcome, RegistrationOutcome.DUPLICATE)
        self.assertEqual(engine.enrolment_count("TST101"), 1)

    def test_capacity_is_never_exceeded(self):
        engine = RegistrationEngine([make_course(capacity=3)])
        requests = [RegistrationRequest(make_learner(i), "TST101") for i in range(1, 10)]
        engine.batch_process_requests(requests)
        self.assertLessEqual(engine.enrolment_count("TST101"), 3)

    def test_registration_lifecycle_rules(self):
        reg = Registration(make_learner(), make_course())
        self.assertEqual(reg.status, RegistrationStatus.PENDING)
        # Cannot complete before confirming.
        with self.assertRaises(ValueError):
            reg.complete()
        reg.confirm()
        reg.complete()
        self.assertEqual(reg.status, RegistrationStatus.COMPLETED)

class TestAssessmentCalculations(unittest.TestCase):
    def setUp(self):
        ConfigurationInstance.reset()

    def tearDown(self):
        ConfigurationInstance.reset()

    def _assessment(self, max_score: float = 100.0) -> Assessment:
        reg = Registration(make_learner(), make_course())
        return Assessment(reg, AssessmentType.EXAM, max_score=max_score)

    def test_percentage_scales_to_non_100_max_score(self):
        # Best of 40 out of a max of 50 == 80%.
        a = self._assessment(max_score=50)
        for s in (30, 40, 25):
            a.record_attempt(s)
        result = a.grade(HighestScoreStrategy())
        self.assertAlmostEqual(result.final_score, 80.0)
        self.assertEqual(result.grade, "A")

    def test_average_strategy_mean(self):
        a = self._assessment()
        for s in (40, 80, 60):
            a.record_attempt(s)
        self.assertAlmostEqual(a.grade(AverageScoreStrategy()).final_score, 60.0)

    def test_grade_letter_follows_configured_boundaries(self):
        a = self._assessment()
        a.record_attempt(72)  # 72% -> grade B (70-79)
        self.assertEqual(a.grade(HighestScoreStrategy()).grade, "B")

    def test_pass_mark_policy_change_flips_pass_fail(self):
        a = self._assessment()
        a.record_attempt(55)  # 55%
        self.assertTrue(a.grade(PassFailStrategy()).passed)  # default pass 50
        ConfigurationInstance().set("pass_mark", 60.0)
        self.assertFalse(a.grade(PassFailStrategy()).passed)  # now below 60

    def test_new_attempt_invalidates_prior_result(self):
        a = self._assessment()
        a.record_attempt(90)
        a.grade(HighestScoreStrategy())
        self.assertIsNotNone(a.result)
        a.record_attempt(30)  # recording a new attempt clears cached result
        self.assertIsNone(a.result)

    def test_grading_without_attempts_raises(self):
        with self.assertRaises(ValueError):
            self._assessment().grade(AverageScoreStrategy())

class TestValidationLogic(unittest.TestCase):
    def test_email_normalised_to_lowercase_and_trimmed(self):
        learner = Learner("Firstname", "Lastname", "  Mixed@Example.CO.ZA ", "0821234567")
        self.assertEqual(learner.email, "mixed@example.co.za")

    def test_phone_accepts_local_and_international_and_strips_spaces(self):
        self.assertEqual(Learner("Firstname", "Lastname", "a@b.co", "082 123 4567").phone, "0821234567")
        self.assertEqual(Learner("Firstname", "Lastname", "a@b.co", "+27821234567").phone, "+27821234567")

    def test_empty_names_rejected(self):
        with self.assertRaises(ValueError):
            Learner("", "Lastname", "a@b.co", "0821234567")
        with self.assertRaises(ValueError):
            Learner("Firstname", "   ", "a@b.co", "0821234567")

    def test_course_capacity_must_be_positive(self):
        with self.assertRaises(ValueError):
            make_course(capacity=0)

    def test_assessment_constructor_validation(self):
        reg = Registration(make_learner(), make_course())
        with self.assertRaises(ValueError):
            Assessment(reg, AssessmentType.EXAM, max_score=0)
        with self.assertRaises(ValueError):
            Assessment("not-a-registration", AssessmentType.EXAM)  # type: ignore[arg-type]

    def test_score_out_of_bounds_rejected(self):
        reg = Registration(make_learner(), make_course())
        a = Assessment(reg, AssessmentType.QUIZ, max_score=100)
        with self.assertRaises(ValueError):
            a.record_attempt(-1)
        with self.assertRaises(ValueError):
            a.record_attempt(101)

if __name__ == "__main__":
    unittest.main()
