from __future__ import annotations
from ..domain_model.learner import Learner
from ..domain_model.support_ticket import (
    TicketPriority, 
    TicketCategory,
    AppealTicket,
    BillingTicket,
    GeneralTicket,
    SupportTicket,
    TechnicalTicket
)


class TicketFactory:
    # Creates concrete SupportTicket instances from a requested type

    # Registry mapping each ticket type to its own class
    _registry: dict[TicketCategory, type[SupportTicket]] = {
        TicketCategory.TECHNICAL: TechnicalTicket,
        TicketCategory.BILLING: BillingTicket,
        TicketCategory.APPEAL: AppealTicket,
        TicketCategory.GENERAL: GeneralTicket
    }

    @classmethod
    def create(cls, ticket_category: TicketCategory, learner: Learner, subject: str, description: str | None = None, priority: TicketPriority | None = None) -> SupportTicket:
        resolved = cls._resolve_category(ticket_category)
        ticket_cls = cls._registry[resolved]
        return ticket_cls(
            learner=learner,
            subject=subject,
            description=description,
            priority=priority
        )

    @classmethod
    def register(cls, ticket_category: TicketCategory, ticket_cls: type[SupportTicket]):
        if not issubclass(ticket_cls, SupportTicket):
            raise ValueError("ticket_cls must be of type SupportTicket")
        cls._registry[ticket_category] = ticket_cls

    @classmethod
    def supported_types(cls):
        return tuple(cls._registry.keys())

    @staticmethod
    def _resolve_category(ticket_category: TicketCategory | str):
        if isinstance(ticket_category, TicketCategory):
            return ticket_category
        try:
            return TicketCategory(str(ticket_category).lower())
        except ValueError as ex:
            valid = ','.join(t.value for t in TicketCategory)
            raise ValueError(
                f"Unknown ticket category {ticket_category!r}. Valid types: {valid}"
            ) from ex
        