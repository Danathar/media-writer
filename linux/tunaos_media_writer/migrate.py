""""Move this computer to TunaOS" as a pure state machine, plus the parsers
for what the host tools print. No GTK and no processes here; the
MigrateController runs `bootc status` and `bootc-rebase` and feeds this.

probing → (unavailable | choose) → checking → review → confirm → running
→ (done | failed)
"""

from __future__ import annotations

import enum
import json
import os
import re
from dataclasses import dataclass
from typing import Callable

from . import strings

CATALOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "catalog.json")
CONFIRM_WORD = "migrate"


class MigrateStep(enum.Enum):
    PROBING = "probing"
    UNAVAILABLE = "unavailable"
    CHOOSE = "choose"
    CHECKING = "checking"
    REVIEW = "review"
    CONFIRM = "confirm"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class Unavailable(enum.Enum):
    NOT_BOOTC = "not-bootc"
    PERMISSION = "permission"


class InvalidTransition(RuntimeError):
    pass


@dataclass(frozen=True)
class Offer:
    """A catalog entry with a `linux` platform block."""

    id: str
    name: str
    description: str
    emoji: str
    image_ref: str
    desktop_name: str = ""

    @property
    def label(self) -> str:
        """The name, plus the desktop when entries share a name (Yellowfin
        GNOME and Yellowfin KDE Plasma)."""
        if not self.desktop_name or self.desktop_name.casefold() in self.name.casefold():
            return self.name
        return f"{self.name} ({self.desktop_name})"


@dataclass(frozen=True)
class ScanResult:
    """`bootc-rebase scan IMAGE`: compatible is None when no verdict was
    printed (the scan failed); error is then the last stderr line."""

    compatible: bool | None
    reasons: tuple[str, ...] = ()
    error: str = ""


@dataclass(frozen=True)
class PlanResult:
    """`bootc-rebase rebase --target-image IMAGE --plan`."""

    text: str
    ok: bool
    error: str = ""


# -- parsers ---------------------------------------------------------
def load_offers(path: str = CATALOG_PATH) -> list[Offer]:
    """Every catalog entry that has a `linux` platform block, in catalog
    order. Raises OSError/ValueError when the file is missing or malformed."""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    entries = data.get("entries") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise ValueError("catalog has no entries")
    offers = []
    for entry in entries:
        linux = entry.get("platforms", {}).get("linux") if isinstance(entry, dict) else None
        if not isinstance(linux, dict) or not isinstance(linux.get("imageRef"), str):
            continue
        offers.append(Offer(
            id=str(entry.get("id", "")),
            name=str(entry.get("name", "")),
            description=str(entry.get("description", "")),
            emoji=str(entry.get("emoji", "")),
            image_ref=linux["imageRef"],
            desktop_name=str(entry.get("desktopName", "")),
        ))
    return offers


def booted_image(status_json: str) -> str | None:
    """The image a `bootc status --json` host booted ("" when it booted
    something other than a container image), or None when it is not a
    booted bootc system (no `status.booted`)."""
    try:
        data = json.loads(status_json)
    except ValueError:
        return None
    status = data.get("status") if isinstance(data, dict) else None
    booted = status.get("booted") if isinstance(status, dict) else None
    if not isinstance(booted, dict):
        return None
    image = booted.get("image")
    image = image.get("image") if isinstance(image, dict) else None
    ref = image.get("image") if isinstance(image, dict) else None
    return ref if isinstance(ref, str) else ""


_VERDICT = re.compile(r"Compatible:\s+(YES|NO)\b")


def parse_scan(stdout: str) -> ScanResult:
    """The verdict of `bootc-rebase scan IMAGE` (text output): the
    `Compatible: YES|NO` line and the `  - reason` lines under it. `--json`
    does not carry the verdict, so the table is what the tool decides on."""
    lines = stdout.splitlines()
    for i, line in enumerate(lines):
        match = _VERDICT.match(line.strip())
        if match is None:
            continue
        reasons = []
        for reason in lines[i + 1:]:
            if not reason.startswith("  - "):
                break
            reasons.append(reason[4:].strip())
        return ScanResult(match.group(1) == "YES", tuple(reasons))
    return ScanResult(None)


def plan_implemented(stdout: str) -> bool:
    """The `Route:` line of `rebase --plan` names an implemented route."""
    routes = [line for line in stdout.splitlines() if line.startswith("Route:")]
    return bool(routes) and all("not yet implemented" not in line for line in routes)


def last_line(lines: list[str]) -> str:
    return next((line.strip() for line in reversed(lines) if line.strip()), "")


# -- the flow --------------------------------------------------------
class MigrateFlow:
    def __init__(self) -> None:
        self.step = MigrateStep.PROBING
        self.unavailable: Unavailable | None = None
        self.booted: str = ""
        self.offers: list[Offer] = []
        self.selected: Offer | None = None
        self.scan: ScanResult | None = None
        self.plan: PlanResult | None = None
        self.log: list[str] = []
        self.error = ""
        self._notice: str | None = None
        self._listeners: list[Callable[["MigrateFlow"], None]] = []
        self._line_listeners: list[Callable[[str], None]] = []

    # -- observation -------------------------------------------------
    def connect(self, listener: Callable[["MigrateFlow"], None]) -> None:
        self._listeners.append(listener)

    def connect_log(self, listener: Callable[[str], None]) -> None:
        """Called with every line the running migration prints."""
        self._line_listeners.append(listener)

    def _changed(self) -> None:
        for listener in list(self._listeners):
            listener(self)

    def _require(self, *steps: MigrateStep) -> None:
        if self.step not in steps:
            raise InvalidTransition(f"{self.step.value} does not accept this")

    def notify(self, message: str) -> None:
        """A one-off message for a toast (the step does not change)."""
        self._notice = message
        self._changed()

    def take_notice(self) -> str | None:
        notice, self._notice = self._notice, None
        return notice

    @property
    def unavailable_message(self) -> str:
        if self.unavailable is Unavailable.PERMISSION:
            return strings.MIGRATE_PROBE_PERMISSION
        return strings.MIGRATE_NOT_BOOTC

    @property
    def visible_offers(self) -> list[Offer]:
        """The offers, minus the image this computer already runs."""
        return [offer for offer in self.offers if offer.image_ref != self.booted]

    @property
    def can_continue(self) -> bool:
        return (self.step is MigrateStep.REVIEW and self.scan is not None and self.scan.compatible is True
                and self.plan is not None and self.plan.ok)

    @property
    def busy(self) -> bool:
        """The host is being changed; nothing may interrupt it."""
        return self.step is MigrateStep.RUNNING

    # -- transitions -------------------------------------------------
    def probe_started(self) -> None:
        self._require(MigrateStep.PROBING, MigrateStep.UNAVAILABLE)
        self.step = MigrateStep.PROBING
        self.unavailable = None
        self._changed()

    def probed(self, booted: str | None, offers: list[Offer], permission_denied: bool = False) -> None:
        """booted: see booted_image(); None = not a bootc system."""
        self._require(MigrateStep.PROBING)
        if permission_denied or booted is None:
            self.unavailable = Unavailable.PERMISSION if permission_denied else Unavailable.NOT_BOOTC
            self.step = MigrateStep.UNAVAILABLE
        else:
            self.booted = booted
            self.offers = offers
            self.step = MigrateStep.CHOOSE
        self._changed()

    def select(self, offer: Offer) -> None:
        self._require(MigrateStep.CHOOSE)
        self.selected = offer
        self.scan = None
        self.plan = None
        self.step = MigrateStep.CHECKING
        self._changed()

    def scanned(self, result: ScanResult) -> None:
        self._require(MigrateStep.CHECKING)
        self.scan = result
        self._checked()

    def planned(self, result: PlanResult) -> None:
        self._require(MigrateStep.CHECKING)
        self.plan = result
        self._checked()

    def _checked(self) -> None:
        if self.scan is not None and self.plan is not None:
            self.step = MigrateStep.REVIEW
        self._changed()

    def proceed(self) -> None:
        """Continue from the review to the typed confirmation."""
        if not self.can_continue:
            raise InvalidTransition("the selected system is not ready to migrate to")
        self.step = MigrateStep.CONFIRM
        self._changed()

    def confirmation_matches(self, text: str) -> bool:
        if self.selected is None:
            return False
        typed = text.strip().casefold()
        accepted = {CONFIRM_WORD, self.selected.name, self.selected.label, self.selected.image_ref}
        return typed in {word.casefold() for word in accepted}

    def start(self, confirmation: str) -> None:
        self._require(MigrateStep.CONFIRM)
        if not self.confirmation_matches(confirmation):
            raise InvalidTransition("confirmation does not match")
        self.log = []
        self.error = ""
        self.step = MigrateStep.RUNNING
        self._changed()

    def output(self, line: str) -> None:
        self._require(MigrateStep.RUNNING)
        self.log.append(line)
        for listener in list(self._line_listeners):
            listener(line)

    def finished(self, ok: bool, error: str = "") -> None:
        self._require(MigrateStep.RUNNING)
        if ok:
            self.step = MigrateStep.DONE
        else:
            self.error = error or strings.MIGRATE_FAILED_FALLBACK
            self.step = MigrateStep.FAILED
        self._changed()

    def back(self) -> None:
        """One page back: review/checking → list, confirm → review,
        failed → list."""
        self._require(MigrateStep.CHECKING, MigrateStep.REVIEW, MigrateStep.CONFIRM, MigrateStep.FAILED)
        if self.step is MigrateStep.CONFIRM:
            self.step = MigrateStep.REVIEW
        else:
            self.step = MigrateStep.CHOOSE
        self._changed()
