"""Conservative bilingual relative-date and time normalization."""

import re
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True)
class ReservationDetails:
    party_size: int | None
    starts_at_utc: datetime | None
    local_date: str | None


class ReservationTimeResolver:
    _time_patterns = (
        re.compile(r"(सुबह|दोपहर|शाम|रात)\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm|बजे)?", re.I),
        re.compile(r"\b(?:at|around)\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", re.I),
        re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|बजे)\b", re.I),
        re.compile(r"\b(\d{1,2}):(\d{2})\b"),
    )
    _party = re.compile(
        r"(?:for|party(?: of)?|table for|के लिए|लोगों के लिए)\s*(\d{1,2})|"
        r"\b(\d{1,2})\s*(?:people|persons|guests|लोग)",
        re.I,
    )

    def __init__(self, timezone_name: str) -> None:
        self.timezone_name = timezone_name
        self._zone = ZoneInfo(timezone_name)

    def local_time_text(self, value_utc: datetime) -> str:
        return value_utc.astimezone(self._zone).strftime("%H:%M")

    def resolve(self, message: str, now_utc: datetime | None = None) -> ReservationDetails:
        now_local = (now_utc or datetime.now(UTC)).astimezone(self._zone)
        party_match = self._party.search(message)
        party_size = (
            next((int(group) for group in party_match.groups() if group), None)
            if party_match
            else None
        )
        lowered = message.casefold()
        target_date = None
        if re.search(r"\b(tomorrow)\b|कल", lowered):
            target_date = now_local.date() + timedelta(days=1)
        elif re.search(r"\b(today|tonight)\b|आज", lowered):
            target_date = now_local.date()
        else:
            date_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", message)
            if date_match:
                try:
                    target_date = datetime.strptime(date_match.group(1), "%Y-%m-%d").date()
                except ValueError:
                    target_date = None

        local_time = None
        parsed_time = None
        for index, pattern in enumerate(self._time_patterns):
            match = pattern.search(message)
            if not match:
                continue
            groups = match.groups()
            if index == 0:
                parsed_time = (groups[0], groups[1], groups[2], groups[3])
            elif index in {1, 2}:
                parsed_time = (None, groups[0], groups[1], groups[2])
            else:
                parsed_time = (None, groups[0], groups[1], None)
            break
        if parsed_time:
            marker, hour_text, minute_text, suffix = parsed_time
            hour, minute = int(hour_text), int(minute_text or 0)
            suffix = (suffix or "").casefold()
            if suffix == "pm" or marker in {"दोपहर", "शाम", "रात"}:
                if hour < 12:
                    hour += 12
            elif suffix == "am" or marker == "सुबह":
                if hour == 12:
                    hour = 0
            if 0 <= hour <= 23 and 0 <= minute <= 59:
                local_time = time(hour, minute)

        starts_at = None
        local_date = target_date.isoformat() if target_date else None
        if target_date is not None and local_time is not None:
            local = datetime.combine(target_date, local_time, tzinfo=self._zone)
            starts_at = local.astimezone(UTC)
        return ReservationDetails(party_size, starts_at, local_date)
