from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class AnovaOvenDevice:
    id: str
    name: str
    device_type: str
    paired_at: str | None = None
    state: dict[str, Any] = field(default_factory=dict)
    available: bool = True
    last_seen: datetime | None = None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> AnovaOvenDevice:
        return cls(
            id=str(data["cookerId"]),
            name=str(data.get("name") or "Anova Precision Oven"),
            device_type=str(data.get("type") or "oven_v2"),
            paired_at=data.get("pairedAt"),
        )

    @classmethod
    def from_config(cls, data: dict[str, Any]) -> AnovaOvenDevice:
        return cls(
            id=str(data["id"]),
            name=str(data.get("name") or "Anova Precision Oven"),
            device_type=str(data.get("device_type") or "oven_v2"),
            paired_at=data.get("paired_at"),
        )

    def as_config(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "device_type": self.device_type,
            "paired_at": self.paired_at,
        }

