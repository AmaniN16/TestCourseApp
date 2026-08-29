from enterprise_app.domain_model import Course, CourseCategory, Learner
from enterprise_app.services import RegistrationEngine, RegistrationRequest

def rule(title: str):
    print("\n" + "=" * 68)
    print(title)
    print("=" * 68)

def make_learners(n: int):
    # create n active learners with unique details
    learners = []
    for i in range(1, n+1):
        learners.append(
            Learner(
                first_name=f"FirstName{i}",
                last_name=f"LastName{i}",
                email=f"learner{i}@example.co.za",
                phone=f"082{i:07d}"
            )
        )

    return learners

def demo_engine():
    rule("2.1 REGISTRATION PROCESSING ENGINE")

    course = Course("SWE101", "Intro to Software Engineering", CourseCategory.SHORT_COURSE, capacity=10)
    engine = RegistrationEngine([course])
    learners = make_learners(20)

    requests = [RegistrationRequest(l, "SWE101") for l in learners]
    requests.append(RegistrationRequest(learners[0], "SWE101")) # Duplicate learner
    requests.append(RegistrationRequest(learners[1], "NULL101")) # Invalid course

    inactive_learner = make_learners(1)[0]
    inactive_learner.deactivate_learner()
    requests.append(RegistrationRequest(inactive_learner, "SWE101")) # Invalid learner

    summary = engine.batch_process_requests(requests)
    print(summary)
    print(f"\nFinal enrolment on SWE101 (capacity=10): {engine.enrolment_count('SWE101')}")

    print("\nSample per-request outcomes:")
    for result in summary.results[:22]:
        print(f" {result.request.learner.get_id()} {result.outcome.value:14} {result.message}")

def demo_concurrency():
    rule("2.3 CONCURRENT PROCESSING")

    course = Course("ENG101", "Engineering 101", CourseCategory.CORPORATE, capacity=5)
    engine = RegistrationEngine([course])
    learners = make_learners(50)
    requests = [RegistrationRequest(l, "ENG101") for l in learners]

    print(f"Simulating {len(requests)} learners registering at the same time for {course.get_capacity()} seats...")
    summary = engine.concurrently_process_request(requests, max_workers=16)

    confirmed = len(summary.successful)
    full_courses = summary.list_all_results().get("course_full", 0)
    print(f"\nConfirmed registrations: {confirmed}")
    print(f"Rejected (course full): {full_courses}")
    print(f"Actual enrolment count: {engine.enrolment_count('ENG101')}")

    print(f"Is course over/under-filled?: {confirmed == course.get_capacity()}")
    unique_learners = {r.registration.learner.get_id() for r in summary.successful}
    print(f"Are there only unique learners (no duplicates)?: {len(unique_learners) == confirmed}")

if __name__ == "__main__":
    demo_engine()
    demo_concurrency()
    print("Deliverable 2 complete \n")
