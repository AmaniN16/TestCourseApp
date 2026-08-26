# Runnable demonstration for Deliverable 1

from enterprise_app.settings import ConfigurationInstance
from enterprise_app.domain_model import (
    Assessment,
    AssessmentType,
    Course,
    CourseCategory,
    Learner,
    Registration,
    TicketCategory
)
from enterprise_app.patterns import (
    TicketFactory,
    HighestScoreStrategy,
    AverageScoreStrategy,
    PassFailStrategy
)

def rule(title: str):
    print("\n" + "=" * 68)
    print(title)
    print("=" * 68)

def domain_model_demo():
    rule("1.1 DOMAIN MODEL")

    learner = Learner("Thina", "Dyantyi", "thina.dyantyi@example.co.za", "0123456789")
    course = Course(
        code="cert-se-01",
        title="Sound Engineer Certification",
        category=CourseCategory.CERTIFICATION,
        capacity=10,
        price=4500.0,
        duration_weeks=12
    )

    print(f"Learner : {learner}")
    print(f"Course : {course}")

    registration = Registration(learner, course)
    print(f"\n{learner.full_name} registered for {course.title}!")
    registration.confirm()
    print(f"Registration status: [{registration.status.value}]")

    # Course capacity check
    print(f"Seats remaining with 1 new enrolment: {course.seats_remaining(1)}")
    print(f"Seats after 10 enrolments: {course.has_available_seats(10)}")

    # Information validation demonstration
    try:
        Learner("Bad", "Email", "not-email", "0123456789")
    except ValueError as ex:
        print(f"Validation blocked malformed email -> {ex}")

    return learner, registration

def singleton_pattern_demo():
    rule("1.2 SINGLETON PATTERN")

    a = ConfigurationInstance()
    b = ConfigurationInstance()
    print(f"Config called twice: {a is b}")
    print(f"Config 1 ID: {id(a)}")
    print(f"Config 2 ID: {id(b)}")

    print(f"Default pass mark: {a.get('pass_mark')}")
    b.set("pass_mark", 60.0)
    print(f"Pass mark updated via Config 2, read via Config 1: {a.get("pass_mark")}")

def factory_pattern_demo(learner: Learner):
    rule("1.2 FACTORY PATTERN")

    requests = [
        (TicketCategory.APPEAL, "Requesting a remark", "I would like a remark of Test 1234"),
        (TicketCategory.TECHNICAL, "Cannot access course videos", "I am unable to play course videos on the internal player"),
        ("billing", "Invoice shows a higher amount", "My bill for this month is higher than usual"),
        ("general", "How do I update my profile picture?", "I keep looking through the profile and I'm seeing nothing")
    ]

    for ticket_category, subject, description in requests:
        ticket = TicketFactory.create(ticket_category, learner, subject, description)
        print(
            f"- {type(ticket).__name__:22} Priority = {ticket.priority.name:8}"
            f"SLA = {ticket.sla_hours}h Team = {ticket.assigned_team}"
        )

    # Behavior demonstration
    t = TicketFactory.create(TicketCategory.GENERAL, learner, "escalation", "I am escalating this")
    print(f"\nGeneral ticket priority before escalation: {t.priority.name}")
    t.escalate()
    print(f"General ticket priority after escalation: {t.priority.name}" )

    try:
        TicketFactory.create("malformed", learner, "x", "blah")
    except ValueError as ex:
        print(f"Factory rejected unknown category -> {ex}")

def strategy_pattern_demo(registration: Registration):
    rule("1.2 STRATEGY PATTERN")

    assessment = Assessment(registration, AssessmentType.EXAM, max_score=100.0)
    for attempt in (35, 89, 67):
        assessment.record_attempt(attempt)
    print(f"Recorded attempts: {assessment.scores}")

    strategies = [
        HighestScoreStrategy(),
        AverageScoreStrategy(),
        PassFailStrategy()
    ]
    for strategy in strategies:
        result = assessment.grade(strategy)
        print(f"- {strategy.name:18} -> {result}")

    print("-" * 68)

    assignment = Assessment(registration, AssessmentType.ASSIGNMENT, max_score=100.0)
    for attempt in (35, 23, 48):
        assignment.record_attempt(attempt)
    print(f"Recorded attempts: {assignment.scores}")

    for strategy in strategies:
            result = assignment.grade(strategy)
            print(f"- {strategy.name:18} -> {result}")

if __name__ == "__main__":
    print(f"{ConfigurationInstance().get('enterprise_app')} - Deliverable 1 demonstration")
    learner, registration = domain_model_demo()
    singleton_pattern_demo()
    factory_pattern_demo(learner)
    strategy_pattern_demo(registration)
    print("All demonstrations completed successfully.\n")
