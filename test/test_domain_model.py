import unittest

from enterprise_app.domain_model import (
    Assessment,
    AssessmentType,
    Course,
    CourseCategory,
    Learner,
    Registration,
    RegistrationStatus
)
from enterprise_app.patterns import AverageScoreStrategy

def make_learner() -> Learner:
    return Learner("Thina", "Dyantyi", "Thina.Dyantyi@ExaMple.co.za", "0123456789")

def make_course(capacity: int = 10) -> Course:
    return Course("TEST101", "Test Course", CourseCategory.CERTIFICATION, capacity)

class TestLearner(unittest.TestCase):
    def test_full_name(self):
        self.assertEqual(make_learner().full_name, "Thina Dyantyi")

    def test_email_normalised(self):
        self.assertEqual(make_learner().email, "thina.dyantyi@example.co.za")

    def test_invalid_email_rejected(self):
        with self.assertRaises(ValueError):
            Learner("Firstname", "Lastname", "invalidemail", "0123456789")

    def test_invalid_phone_rejected(self):
        with self.assertRaises(ValueError):
            Learner("Firstname", "Lastname", "example@email.co.za", "12345")

    def test_status_transitions(self):
        learner = make_learner()
        self.assertTrue(learner.is_active())
        learner.deactivate_learner()
        self.assertFalse(learner.is_active())

class TestCourse(unittest.TestCase):
    def test_capacity_validation(self):
        with self.assertRaises(ValueError):
            make_course(capacity=0)

    def test_seat_availability(self):
        course = make_course(capacity=2)
        self.assertTrue(course.has_available_seats(1))
        self.assertFalse(course.has_available_seats(3))
        self.assertEqual(course.seats_remaining(1), 1)

class TestRegistration(unittest.TestCase):
    def test_confirm_and_complete_flow(self):
        reg = Registration(make_learner(), make_course())
        self.assertEqual(reg.get_status(), RegistrationStatus.PENDING)
        reg.confirm()
        self.assertEqual(reg.get_status(), RegistrationStatus.CONFIRMED)
        reg.complete()
        self.assertEqual(reg.get_status(), RegistrationStatus.COMPLETED)

    def test_pending_cannot_complete(self):
        reg = Registration(make_learner(), make_course())
        with self.assertRaises(ValueError):
            reg.complete()

    def test_inactive_learner_cannot_register(self):
        learner = make_learner()
        learner.deactivate_learner()
        with self.assertRaises(ValueError):
            Registration(learner, make_course())

class TestAssessment(unittest.TestCase):
    def test_score_bounds_enforced(self):
        reg = Registration(make_learner(), make_course())
        assessment = Assessment(reg, AssessmentType.QUIZ)
        with self.assertRaises(ValueError):
            assessment.record_attempt(150)

    def test_grade_requires_attempt(self):
        reg = Registration(make_learner(), make_course())
        assessment = Assessment(reg, AssessmentType.QUIZ)
        with self.assertRaises(ValueError):
            assessment.grade(AverageScoreStrategy())

if __name__ == "__main__":
    unittest.main()
