"""
Assessment class records a learner's attempt scores for a course and 
interprets it (final mark, pass/fail) using a pluggable grading
strategy. This keeps the instance free of grading policy so that
new grading schemes can be added without changing this class.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import Enum

from .registration import Registration

class AssessmentType(Enum):
    QUIZ = "quiz"
    ASSIGNMENT = "assignment"
    EXAM = "exam"
    PRACTICAL = "practical"

@dataclass(frozen=True)
class AssessmentResult:
    # Immutable outcome produced by a grading strategy
    final_score: float
    grade: str
    passed: bool
    strategy_name: str

    def __str__(self):
        outcome = "PASS" if self.passed else "FAIL"
        return (
            f"{self.final_score:.1f}% (grade {self.grade}) - {outcome}"
            f"[{self.strategy_name}]"
        )

class Assessment:
    def __init__(self, registration: Registration, assessment_type: AssessmentType, max_score: float = 100.0, title: str = "", assessment_id: str | None = None):
        if not isinstance(registration, Registration):
            raise ValueError("registration must be a Registration instance")
        if not isinstance(assessment_type, AssessmentType):
            raise ValueError("assessment type must be an AssessmentType instance")
        if max_score <= 0:
            raise ValueError("max score must be positive")
        
        self._id = assessment_id or f"ASM-({uuid.uuid4().hex[:10].upper()})"
        self._registration = registration
        self._assessment_type = assessment_type
        self._max_score = float(max_score)
        self._title = title.strip() or assessment_type.value.title()
        self._scores: list[float] = []
        self._result: AssessmentResult | None = None

    @property
    def id(self):
        return self._id

    @property
    def registration(self):
        return self._registration

    @property
    def assessment_type(self):
        return self._assessment_type

    @property
    def max_score(self):
        return self._max_score

    @property
    def scores(self):
        # Return a copy so callers cannot mutate internal state directly
        return tuple(self._scores)

    @property
    def result(self):
        return self._result

    def record_attempt(self, raw_score: float):
        # Records a single raw score for one attempt at this assessment
        if raw_score < 0 or raw_score > self._max_score:
            raise ValueError(f"Score must be between 0 and {self._max_score}, got {raw_score}")

        self._scores.append(float(raw_score))
        # A new attempt invalidates any previously computed result
        self._result = None

    def grade(self, strategy):
        # Compute and store the result using the supplied grading strategy
        if not self._scores:
            raise ValueError("Cannot grade an assessment with no attempts")
        # `strategy` is any object implementing GradingStrategy interface.
        self._result = strategy.calculate(self._scores, self._max_score)
        return self._result

    def __repr__(self):
        return (
            f"Assessment(id={self._id!r}, type={self._assessment_type.value!r}, "
            f"attempts={len(self._scores)}, "
            f"result={self._result})"
        )