"""Persistent, explicitly unreviewed industry ETF selections."""

import fcntl
import json
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import cast

from market_data.domain.catalog import Scope, decode_json, json_object

_TICKER = re.compile(r"[A-Z0-9][A-Z0-9.=-]{0,29}")


def _text(data: dict[str, object], key: str) -> str:
    value = data[key]
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string")
    return value


@dataclass(frozen=True, slots=True)
class IndustryEtfOverride:
    scope: Scope
    node_id: str
    symbol: str
    effective_from: date

    def __post_init__(self) -> None:
        if not self.node_id or self.node_id != self.node_id.strip():
            raise ValueError("An exact industry ID is required")
        if not _TICKER.fullmatch(self.symbol):
            raise ValueError("Enter a valid uppercase Yahoo Finance ticker")
        if type(self.effective_from) is not date:
            raise ValueError("An effective date is required")


class IndustryEtfOverrideStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self) -> tuple[IndustryEtfOverride, ...]:
        try:
            raw = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return ()
        try:
            data = json_object(decode_json(raw), "override file")
            if set(data) != {"version", "overrides"}:
                raise ValueError("Invalid override file structure")
            values = data["overrides"]
            if (
                type(data["version"]) is not int
                or data["version"] != 1
                or not isinstance(values, list)
            ):
                raise ValueError("Unsupported override file version or entries")
            entries: list[IndustryEtfOverride] = []
            for value in cast(list[object], values):
                item = json_object(value, "override entry")
                if set(item) != {
                    "region_id", "classification_id", "classification_version",
                    "node_id", "symbol", "effective_from",
                }:
                    raise ValueError("Invalid override entry")
                entries.append(
                    IndustryEtfOverride(
                        scope=Scope(
                            _text(item, "region_id"), _text(item, "classification_id"),
                            _text(item, "classification_version"),
                        ),
                        node_id=_text(item, "node_id"),
                        symbol=_text(item, "symbol"),
                        effective_from=date.fromisoformat(_text(item, "effective_from")),
                    )
                )
            if len({(entry.scope, entry.node_id) for entry in entries}) != len(entries):
                raise ValueError("Duplicate industry ETF overrides")
            return tuple(entries)
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Invalid industry ETF override file {self.path}: {error}") from error

    def set(self, entry: IndustryEtfOverride) -> None:
        self._update(entry.scope, entry.node_id, entry)

    def remove(self, scope: Scope, node_id: str) -> None:
        self._update(scope, node_id, None)

    def _update(
        self, scope: Scope, node_id: str, replacement: IndustryEtfOverride | None
    ) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock_path = self.path.with_name(self.path.name + ".lock")
        with lock_path.open("a", encoding="utf-8") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                entries = [
                    item for item in self.load()
                    if (item.scope, item.node_id) != (scope, node_id)
                ]
                if replacement is not None:
                    entries.append(replacement)
                data = {
                    "version": 1,
                    "overrides": [
                        {
                            "region_id": item.scope.region_id,
                            "classification_id": item.scope.classification_id,
                            "classification_version": item.scope.classification_version,
                            "node_id": item.node_id,
                            "symbol": item.symbol,
                            "effective_from": item.effective_from.isoformat(),
                        }
                        for item in sorted(
                            entries,
                            key=lambda item: (
                                item.scope.region_id, item.scope.classification_id,
                                item.scope.classification_version, item.node_id,
                            ),
                        )
                    ],
                }
                temporary: str | None = None
                try:
                    with tempfile.NamedTemporaryFile(
                        mode="w", encoding="utf-8", dir=self.path.parent, delete=False
                    ) as stream:
                        temporary = stream.name
                        json.dump(data, stream, indent=2)
                        stream.write("\n")
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temporary, self.path)
                    temporary = None
                finally:
                    if temporary is not None:
                        os.unlink(temporary)
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)
