"""Gemeinsames Vertragspaket SDLC: Parser für factory-spec/v1."""

from sdlc_contracts.checksum import body_checksum
from sdlc_contracts.factory_spec import (
    AcceptanceCriterion,
    DesignRisk,
    DesignSection,
    FactorySpec,
    FactorySpecError,
    TicketPlanItem,
    parse,
    to_canonical_dict,
)

__version__ = "2.2.0"

__all__ = [
    "AcceptanceCriterion",
    "DesignRisk",
    "DesignSection",
    "FactorySpec",
    "FactorySpecError",
    "TicketPlanItem",
    "__version__",
    "body_checksum",
    "parse",
    "to_canonical_dict",
]
