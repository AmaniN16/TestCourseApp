from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from ..settings.configuration import ConfigurationInstance
from ..domain_model.assessment import AssessmentResult

class GradingStrategy(ABC):
    # Interface every grading strategy must implement

    @property
    @abstractmethod
    def name(self) -> str:
        # Typed name of the strategy (recorded on the result)
        pass

    @abstractmethod
    def calculate(self, scores: Sequence[float], max_score: float) -> AssessmentResult:
        # Turn raw attempt scores into a final AssessmentResult
        pass

    @staticmethod
    def _build_result(percentage: float, name: str):
        config = ConfigurationInstance()
        percentage = round(percentage, 2)
        return AssessmentResult(
            final_score=percentage,
            grade=config.get_grade(percentage),
            passed=config.is_passing(percentage),
            strategy_name=name
        )

    @staticmethod
    def _require_scores(scores: Sequence[float]):
        if not scores:
            raise ValueError("At least one score is required to grade")

class HighestScoreStrategy(GradingStrategy):
    # Use the learner's best attempt for the final score
    @property
    def name(self) -> str:
        return "Highest Score"

    def calculate(self, scores: Sequence[float], max_score: float) -> AssessmentResult:
        self._require_scores(scores)
        percentage = max(scores) / max_score * 100
        return self._build_result(percentage, self.name)

class AverageScoreStrategy(GradingStrategy):
    # Use the average of all attempts for the final score
    @property
    def name(self) -> str:
        return "Average Score"

    def calculate(self, scores: Sequence[float], max_score: float) -> AssessmentResult:
        self._require_scores(scores)
        percentage = (sum(scores) / len(scores)) / max_score * 100
        return self._build_result(percentage, self.name)

class PassFailStrategy(GradingStrategy):
    # Pass/Fail based on the best attempt reaching the pass mark
    # Returns a simple P / F grade rather than a letter grade
    @property
    def name(self) -> str:
        return "Pass/Fail"

    def calculate(self, scores: Sequence[float], max_score: float) -> AssessmentResult:
        self._require_scores(scores)
        percentage = round(max(scores) / max_score * 100, 2)
        passed = ConfigurationInstance().is_passing(percentage)
        return AssessmentResult(
            final_score=percentage,
            grade="P" if passed else "F",
            passed=passed,
            strategy_name=self.name
        )