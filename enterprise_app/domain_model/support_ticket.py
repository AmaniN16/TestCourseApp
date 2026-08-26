from __future__ import annotations
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from enum import Enum

from .learner import Learner

class TicketPriority(Enum):
    # Support ticket priority, ordered from lowest to highest urgency
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

class TicketStatus(Enum):
    # State of a support ticket
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CANCELLED = "cancelled"

class TicketCategory(Enum):
    #  The categories of support tickets
    TECHNICAL = "technical"
    BILLING = "billing"
    APPEAL = "appeal"
    GENERAL = "general"

class SupportTicket(ABC):
    # Abstract base class for all support tickets
    def __init__(self, learner: Learner, subject: str, description: str, priority: TicketPriority | None = None, ticket_id: str | None = None):
        if not isinstance(learner, Learner):
            raise ValueError("learner must be a Learner instance")
        if not subject or not subject.strip():
            raise ValueError("subject must not be empty")
        if not description or not description.strip():
            raise ValueError("description must not be empty")

        self.id = ticket_id or f"T-{uuid.uuid4().hex[:10].upper()}"
        self.learner = learner
        self.subject = subject.strip()
        self.description = description.strip()
        self._priority = priority or self.default_priority
        self.status = TicketStatus.OPEN
        self.created_at = datetime.now()

    @property
    @abstractmethod
    def ticket_category(self) -> TicketCategory:
        # The category of the ticket 
        pass

    @property
    @abstractmethod
    def default_priority(self) -> TicketPriority:
        # The priority assigned to a ticket when a caller doesn't specify one
        pass

    @property
    @abstractmethod
    def sla_hours(self) -> int:
        # Target ticket resolution time, in hours, for this ticket type
        pass

    @property
    @abstractmethod
    def assigned_team(self) -> int:
        # The team responsible for resolving this ticket type
        pass

    
    def get_id(self):
        return self.id

    def get_learner(self):
        return self.learner

    def get_subject(self):
        return self.subject

    def get_description(self):
        return self.description

    @property
    def priority(self) -> TicketPriority:
        return self._priority

    def get_status(self):
        return self.status

    def get_created_at(self):
        return self.created_at

    def sla_due_at(self):
        return self.created_at + timedelta(hours=self.sla_hours)

    def escalate(self):
        # Raise the priority by one level, maximum being CRITICAL
        next_level = min(self._priority.value + 1, TicketPriority.CRITICAL.value)
        self._priority = TicketPriority(next_level)

    def start_ticket(self):
        if self.status is TicketStatus.CANCELLED:
            raise ValueError("Cancelled tickets cannot be moved to in progress")
        self.status = TicketStatus.IN_PROGRESS

    def resolve(self):
        if self.status is TicketStatus.CANCELLED:
            raise ValueError("A cancelled ticket cannot be resolved")
        self.status = TicketStatus.RESOLVED

    def cancel(self):
        if self.status is TicketStatus.RESOLVED:
            raise ValueError("A resolved ticket cannot be cancelled")

    def __repr__(self):
        return (
            f"{type(self).__name__}(id={self.id!r}, "
            f"learner={self.learner.get_id!r}, priority={self.priority.name!r}, "
            f"status={self.status.value!r}, team={self.assigned_team!r})"
        )

class TechnicalTicket(SupportTicket):
    # Platform or technical problems such as login failure, video playback, etc.
    @property
    def ticket_category(self):
        return TicketCategory.TECHNICAL

    @property
    def default_priority(self):
        return TicketPriority.HIGH

    @property
    def sla_hours(self):
        return 8

    @property
    def assigned_team(self):
        return "Technical Support"

class BillingTicket(SupportTicket):
    # Payment issues, invoice, and refund queries
    @property
    def ticket_category(self):
        return TicketCategory.BILLING

    @property
    def default_priority(self):
        return TicketPriority.MEDIUM

    @property
    def sla_hours(self):
        return 24

    @property
    def assigned_team(self):
        return "Finance / Billing"

class AppealTicket(SupportTicket):
    # Disputes in assessment results
    @property
    def ticket_category(self):
        return TicketCategory.APPEAL

    @property
    def default_priority(self):
        return TicketPriority.HIGH

    @property
    def sla_hours(self):
        return 8

    @property
    def assigned_team(self):
        return "Academic Board"

class GeneralTicket(SupportTicket):
    # Any general thing that doesn't fit a specific category
    @property
    def ticket_category(self):
        return TicketCategory.GENERAL

    @property
    def default_priority(self):
        return TicketPriority.LOW

    @property
    def sla_hours(self):
        return 72

    @property
    def assigned_team(self):
        return "General Enquiries"
    
