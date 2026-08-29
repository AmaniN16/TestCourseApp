from __future__ import annotations

import argparse
import cProfile
import io
import pstats
import time
from pstats import SortKey

from enterprise_app.domain_model import (
    Assessment,
    AssessmentType,
    Course,
    CourseCategory,
    Learner,
    Registration,
)
from enterprise_app.monitoring import Bugzot
from enterprise_app.patterns import (
    AverageScoreStrategy,
    HighestScoreStrategy,
    PassFailStrategy
)
from enterprise_app.services import RegistrationEngine, RegistrationRequest

# Workload sizes - large enough to make hot paths visible to the profiler.
NUM_LEARNERS = 20_000
COURSE_CAPACITY = 5_000
NUM_GRADINGS = 20_000


def make_learners(n: int) -> list[Learner]:
    return [
        Learner(f"First{i}", "Last", f"learner{i}@example.co.za", f"082{i:07d}")
        for i in range(1, n + 1)
    ]


def workload() -> None:
    """One representative run of the application's hot paths."""
    learners = make_learners(NUM_LEARNERS)
    monitor = Bugzot(source="profiling")

    # Sequential registration
    course_seq = Course("SEQ01", "Sequential", CourseCategory.SHORT_COURSE, COURSE_CAPACITY)
    engine_seq = RegistrationEngine([course_seq], monitor=monitor)
    engine_seq.batch_process_requests([RegistrationRequest(lr, "SEQ01") for lr in learners])

    # Concurrent registration
    course_conc = Course("CON01", "Concurrent", CourseCategory.CERTIFICATION, COURSE_CAPACITY)
    engine_conc = RegistrationEngine([course_conc], monitor=monitor)
    engine_conc.concurrently_process_request(
        [RegistrationRequest(lr, "CON01") for lr in learners], max_workers=16
    )

    # Assessment grading across all strategies
    reg = Registration(learners[0], Course("ASM", "A", CourseCategory.SHORT_COURSE, 10))
    strategies = [
        HighestScoreStrategy(),
        AverageScoreStrategy(),
        PassFailStrategy()
    ]
    for _ in range(NUM_GRADINGS):
        assessment = Assessment(reg, AssessmentType.EXAM, max_score=100)
        for s in (40, 80, 60):
            assessment.record_attempt(s)
        for strategy in strategies:
            assessment.grade(strategy)


def wall_clock_summary() -> None:
    """Coarse timing of each phase (complements the function-level profile)."""
    learners = make_learners(NUM_LEARNERS)
    monitor = Bugzot(source="timing")

    course_seq = Course("SEQ01", "Sequential", CourseCategory.SHORT_COURSE, COURSE_CAPACITY)
    engine_seq = RegistrationEngine([course_seq], monitor=monitor)
    reqs = [RegistrationRequest(lr, "SEQ01") for lr in learners]
    t0 = time.perf_counter()
    engine_seq.batch_process_requests(reqs)
    seq_s = time.perf_counter() - t0

    course_conc = Course("CON01", "Concurrent", CourseCategory.CERTIFICATION, COURSE_CAPACITY)
    engine_conc = RegistrationEngine([course_conc], monitor=monitor)
    reqs = [RegistrationRequest(lr, "CON01") for lr in learners]
    t0 = time.perf_counter()
    engine_conc.concurrently_process_request(reqs, max_workers=16)
    conc_s = time.perf_counter() - t0

    print("Wall-clock phase timing")
    print("=" * 60)
    print(f"Learners per phase        : {NUM_LEARNERS:,}")
    print(f"Sequential registration   : {seq_s:8.3f} s "
          f"({NUM_LEARNERS / seq_s:,.0f} req/s)")
    print(f"Concurrent registration   : {conc_s:8.3f} s "
          f"({NUM_LEARNERS / conc_s:,.0f} req/s)")
    speedup = seq_s / conc_s if conc_s else 0.0
    print(f"Concurrent vs sequential  : {speedup:8.2f}x")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dump", metavar="FILE", help="write raw pstats for snakeviz")
    parser.add_argument("--top", type=int, default=20, help="functions to show")
    args = parser.parse_args()

    wall_clock_summary()

    profiler = cProfile.Profile()
    profiler.enable()
    workload()
    profiler.disable()

    if args.dump:
        profiler.dump_stats(args.dump)
        print(f"Raw stats written to {args.dump} "
              f"(view with: snakeviz {args.dump})\n")

    stream = io.StringIO()
    stats = pstats.Stats(profiler, stream=stream).strip_dirs()

    print("Top functions by cumulative time")
    print("=" * 60)
    stats.sort_stats(SortKey.CUMULATIVE).print_stats(args.top)
    print(stream.getvalue())

    stream = io.StringIO()
    stats.stream = stream
    print("Top functions by total (internal) time")
    print("=" * 60)
    stats.sort_stats(SortKey.TIME).print_stats(args.top)
    print(stream.getvalue())


if __name__ == "__main__":
    main()
