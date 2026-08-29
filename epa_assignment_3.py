from enterprise_app.domain_model import Course, CourseCategory, Learner
from enterprise_app.monitoring import Bugzot, EventCategory
from enterprise_app.services import RegistrationEngine, RegistrationRequest

def rule(title: str):
    print("\n" + "=" * 68)
    print(title)
    print("=" * 68)

def make_learners(n: int) -> list[Learner]:
    return [
        Learner(
            first_name=f"Learner{i}",
            last_name="Test",
            email=f"learner{i}@example.co.za",
            phone=f"082{i:07d}"
        )
        for i in range(1, n + 1)
    ]

def build_workload(engine: RegistrationEngine) -> list[RegistrationRequest]:
    # deliberately triggers every monitored failure mode
    learners = make_learners(6)
    requests = [RegistrationRequest(l, "SWE101") for l in learners]
    requests.append(RegistrationRequest(learners[0], "SWE101"))
    requests.append(RegistrationRequest(learners[1], "NULL101"))

    inactive = make_learners(1)[0]
    inactive.deactivate_learner()
    requests.append(RegistrationRequest(inactive, "SWE101"))
    return requests

def demo_bugzot():
    bugzot = Bugzot(source="registration-engine")
    course = Course("SWE101", "Intro to Software Engineering", CourseCategory.SHORT_COURSE, capacity=10)
    engine = RegistrationEngine([course], monitor=bugzot)

    engine.batch_process_requests(build_workload(engine))

    rush_course = Course("ENG101", "Engineering 101", CourseCategory.CORPORATE, capacity=5)
    engine2 = RegistrationEngine([rush_course], monitor=bugzot)
    engine2.concurrently_process_request(
        [RegistrationRequest(l, "ENG101") for l in make_learners(30)],
        max_workers=16
    )

    rule("3.1 BUGZOT EVENT RECORDING")
    print(bugzot.event_report())

    print("\nCapacity errors:")
    for event in bugzot.events_by_category(EventCategory.CAPACITY_ERROR):
        print(" " + event.format_line())

    print("\nExample event as record")
    print(" " + str(bugzot.events_by_category(EventCategory.DUPLICATE_REGISTRATION)[0].as_dict()))

    rule("3.2 BUGZOT PERFORMANCE MONITORING")
    print(bugzot.performance_report())

if __name__ == "__main__":
    demo_bugzot()