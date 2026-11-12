"""Gemeinsames Vertragspaket SDLC: Parser für factory-spec/v1."""

from sdlc_contracts.checksum import body_checksum
from sdlc_contracts.factory_spec import (
    AcceptanceCriterion,
    FactorySpec,
    FactorySpecError,
    TicketPlanItem,
    parse,
    to_canonical_dict,
)

__version__ = "1.1.0"

__all__ = [
    "AcceptanceCriterion",
    "FactorySpec",
    "FactorySpecError",
    "TicketPlanItem",
    "__version__",
    "body_checksum",
    "parse",
    "to_canonical_dict",
]
