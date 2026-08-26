# Enterprise design patterns used by the platform

from .ticket_factory import TicketFactory
from .grading_strategy import (
    GradingStrategy,
    HighestScoreStrategy,
    AverageScoreStrategy,
    PassFailStrategy
)

__all__ = [
    "TicketFactory",
    "GradingStrategy",
    "HighestScoreStrategy",
    "AverageScoreStrategy",
    "PassFailStrategy"
]