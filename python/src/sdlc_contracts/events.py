"""Ereignis-Umschlag sdlc-event/v1 und Empfangsbestätigung sdlc-receipt/v1 (Spec A-8, A-9)."""

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID

_EVENT_TYPE_RE = re.compile(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*")
_TRACE_ID_RE = re.compile(r"[0-9a-f]{32}")
_CHECKSUM_RE = re.compile(r"sha256:[0-9a-f]{64}")


def _require(data: dict, key: str) -> Any:
    if key not in data:
        raise ValueError(f"{key} fehlt")
    return data[key]


def _uuid(value: Any) -> UUID:
    """UUID in kanonischer Form (klein, mit Bindestrichen), wie im Schema."""
    if not isinstance(value, str):
        raise ValueError("event_id muss ein String sein")
    parsed = UUID(value)
    if str(parsed) != value:
        raise ValueError(f"event_id nicht kanonisch: {value}")
    return parsed


def _aware(value: datetime, name: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} braucht eine Zeitzone")
    return value


def _time_to_str(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _time_from_str(value: Any, name: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"{name} muss ein String sein")
    return _aware(datetime.fromisoformat(value), name)


@dataclass(frozen=True)
class Source:
    system: str
    instance: str

    def __post_init__(self) -> None:
        if not self.system:
            raise ValueError("source.system fehlt")
        if not self.instance:
            raise ValueError("source.instance fehlt")

    def to_dict(self) -> dict[str, str]:
        return {"system": self.system, "instance": self.instance}

    @classmethod
    def from_dict(cls, data: dict) -> "Source":
        return cls(system=_require(data, "system"), instance=_require(data, "instance"))


@dataclass(frozen=True)
class SpecRef:
    ref: str
    version: int
    checksum: str

    def __post_init__(self) -> None:
        if not self.ref:
            raise ValueError("spec_ref.ref fehlt")
        if not isinstance(self.version, int) or self.version < 1:
            raise ValueError("spec_ref.version muss eine Ganzzahl >= 1 sein")
        if not _CHECKSUM_RE.fullmatch(self.checksum):
            raise ValueError("spec_ref.checksum ungültig")

    def to_dict(self) -> dict[str, Any]:
        return {"ref": self.ref, "version": self.version, "checksum": self.checksum}

    @classmethod
    def from_dict(cls, data: dict) -> "SpecRef":
        return cls(
            ref=_require(data, "ref"),
            version=_require(data, "version"),
            checksum=_require(data, "checksum"),
        )


@dataclass(frozen=True)
class SdlcEvent:
    event_id: UUID
    event_type: str
    occurred_at: datetime
    trace_id: str
    source: Source
    spec_ref: SpecRef | None
    payload: dict[str, Any]

    def __post_init__(self) -> None:
        if not _EVENT_TYPE_RE.fullmatch(self.event_type):
            raise ValueError(f"event_type ungültig: {self.event_type}")
        _aware(self.occurred_at, "occurred_at")
        if not _TRACE_ID_RE.fullmatch(self.trace_id):
            raise ValueError("trace_id muss 32 Hex-Kleinbuchstaben sein")
        object.__setattr__(self, "payload", dict(self.payload))

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "event_id": str(self.event_id),
            "event_type": self.event_type,
            "occurred_at": _time_to_str(self.occurred_at),
            "trace_id": self.trace_id,
            "source": self.source.to_dict(),
            "payload": dict(self.payload),
        }
        if self.spec_ref is not None:
            data["spec_ref"] = self.spec_ref.to_dict()
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "SdlcEvent":
        spec_ref = data.get("spec_ref")
        return cls(
            event_id=_uuid(_require(data, "event_id")),
            event_type=_require(data, "event_type"),
            occurred_at=_time_from_str(_require(data, "occurred_at"), "occurred_at"),
            trace_id=_require(data, "trace_id"),
            source=Source.from_dict(_require(data, "source")),
            spec_ref=None if spec_ref is None else SpecRef.from_dict(spec_ref),
            payload=_require(data, "payload"),
        )


class ReceiptStatus(Enum):
    ACCEPTED = "accepted"
    DUPLICATE = "duplicate"
    REJECTED = "rejected"


@dataclass(frozen=True)
class Receipt:
    event_id: UUID
    receiver: str
    status: ReceiptStatus
    reason: str | None
    received_at: datetime

    def __post_init__(self) -> None:
        if not self.receiver:
            raise ValueError("receiver fehlt")
        _aware(self.received_at, "received_at")
        if self.status is ReceiptStatus.REJECTED and not self.reason:
            raise ValueError("rejected braucht reason")
        if self.reason == "":
            raise ValueError("reason darf nicht leer sein")

    @classmethod
    def accepted(cls, event_id: UUID, receiver: str, received_at: datetime) -> "Receipt":
        return cls(event_id, receiver, ReceiptStatus.ACCEPTED, None, received_at)

    @classmethod
    def duplicate(cls, event_id: UUID, receiver: str, received_at: datetime) -> "Receipt":
        return cls(event_id, receiver, ReceiptStatus.DUPLICATE, None, received_at)

    @classmethod
    def rejected(
        cls, event_id: UUID, receiver: str, reason: str | None, received_at: datetime
    ) -> "Receipt":
        return cls(event_id, receiver, ReceiptStatus.REJECTED, reason, received_at)

    def to_dict(self) -> dict[str, str]:
        data = {
            "event_id": str(self.event_id),
            "receiver": self.receiver,
            "status": self.status.value,
            "received_at": _time_to_str(self.received_at),
        }
        if self.reason is not None:
            data["reason"] = self.reason
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Receipt":
        return cls(
            event_id=_uuid(_require(data, "event_id")),
            receiver=_require(data, "receiver"),
            status=ReceiptStatus(_require(data, "status")),
            reason=data.get("reason"),
            received_at=_time_from_str(_require(data, "received_at"), "received_at"),
        )
