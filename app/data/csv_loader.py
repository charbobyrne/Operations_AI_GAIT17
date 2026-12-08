import re
from io import BytesIO

import pandas as pd


class CSVValidationError(ValueError):
    """Raised when an uploaded file cannot be used by the analysis pipeline."""


DELIMITERS = (",", ";", "\t", "|")


def _header_line(contents: bytes) -> str:
    text = contents[:4096].decode("utf-8-sig", errors="replace")
    return text.splitlines()[0] if text.strip() else ""


def detect_delimiter(contents: bytes) -> str:
    """The delimiter that splits the header into the most columns; a comma if none does."""

    header = _header_line(contents)
    counts = {delimiter: header.count(delimiter) for delimiter in DELIMITERS}
    best = max(counts, key=counts.get)
    return best if counts[best] else ","


def load_csv(contents: bytes) -> pd.DataFrame:
    """Read a CSV with a comma, semicolon, tab, or pipe delimiter.

    Semicolon files are read with a decimal comma, as spreadsheet exports in many European
    locales use one. A row with more fields than the header is rejected, because pandas would
    otherwise turn the extra field into a row label and shift every value into the wrong column.
    """

    if not contents:
        raise CSVValidationError("The uploaded CSV is empty.")
    delimiter = detect_delimiter(contents)
    try:
        frame = pd.read_csv(
            BytesIO(contents), sep=delimiter, decimal="," if delimiter == ";" else "."
        )
    except Exception as exc:
        raise CSVValidationError("The file could not be parsed as a CSV.") from exc
    if not isinstance(frame.index, pd.RangeIndex):
        raise CSVValidationError(
            "Some rows have more fields than the header, so the columns would not line up. "
            "Check the delimiter and decimal separator, then export the file again."
        )
    if frame.empty:
        raise CSVValidationError("The CSV has no data rows.")
    if frame.columns.empty:
        raise CSVValidationError("The CSV has no columns.")
    return convert_clock_durations(frame)


def candidate_numeric_columns(frame: pd.DataFrame) -> list[str]:
    candidates: list[str] = []
    for column in frame.columns:
        converted = pd.to_numeric(frame[column], errors="coerce")
        if converted.notna().any():
            candidates.append(str(column))
    return candidates


# Name parts that suggest a duration, and parts that suggest an identifier or a count.
DURATION_WORDS = frozenset(
    ["s", "sec", "secs", "second", "seconds", "ms", "msec", "millis", "milliseconds", "min", "mins", "minute", "minutes", "h", "hr", "hrs", "hour", "hours", "day", "days", "duration", "durations", "time", "times", "elapsed"]
)
IDENTIFIER_WORDS = frozenset(["id", "ids", "no", "num", "number", "serial", "ref", "code", "key", "index", "idx"])


def _name_words(name: str) -> set[str]:
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", name)
    return {word.lower() for word in re.split(r"[^A-Za-z0-9]+", spaced) if word}


# Phone, ERP and MES systems often export durations as clock text ("00:02:53"). Such a column is
# converted to seconds so it can be analyzed. H:MM:SS is converted unless the name says it holds
# a time of day; M:SS also needs a name that says it is a duration, since "12:30" could be a clock
# time. Values that do not match stay as text and are excluded as non-numeric, as before.
CLOCK_HMS = re.compile(r"^\s*(\d{1,3}):([0-5]\d):([0-5]\d(?:\.\d+)?)\s*$")
CLOCK_MS = re.compile(r"^\s*(\d{1,3}):([0-5]\d(?:\.\d+)?)\s*$")
CLOCK_SHARE = 0.9
TIME_OF_DAY_WORDS = frozenset(
    ["at", "clock", "start", "started", "begin", "end", "ended", "finish", "finished", "arrived",
     "arrival", "opened", "closed", "logged", "placed", "called", "answered", "submitted",
     "timestamp", "date", "datetime", "check"]
)


def _clock_seconds(value: object, pattern: re.Pattern) -> float | None:
    match = pattern.match(value) if isinstance(value, str) else None
    if not match:
        return None
    parts = [float(part) for part in match.groups()]
    return sum(part * 60**power for power, part in enumerate(reversed(parts)))


def convert_clock_durations(frame: pd.DataFrame) -> pd.DataFrame:
    """Clock-text duration columns become seconds; their names are kept in attrs."""

    converted = []
    for column in frame.columns:
        if frame[column].dtype != object:
            continue
        words = _name_words(str(column))
        if words & TIME_OF_DAY_WORDS:
            continue
        text = frame[column].dropna().astype(str)
        text = text[text.str.strip() != ""]
        if text.empty:
            continue
        patterns = [CLOCK_HMS] + ([CLOCK_MS] if words & DURATION_WORDS else [])
        for pattern in patterns:
            if text.str.match(pattern).mean() >= CLOCK_SHARE:
                seconds = frame[column].map(lambda value, p=pattern: _clock_seconds(value, p))
                frame[column] = seconds.where(seconds.notna(), frame[column]).infer_objects()
                converted.append(str(column))
                break
    frame.attrs["clock_columns"] = converted
    return frame


def _is_identifier(frame: pd.DataFrame, column: str) -> bool:
    if _name_words(column) & IDENTIFIER_WORDS:
        return True
    values = pd.to_numeric(frame[column], errors="coerce").dropna()
    is_whole = len(values) > 1 and bool((values == values.round()).all())
    return is_whole and values.is_unique and (values.is_monotonic_increasing or values.min() > 1e5)


UNIT_WORDS = {
    "milliseconds": {"ms", "msec", "msecs", "millis", "millisecond", "milliseconds"},
    "seconds": {"s", "sec", "secs", "second", "seconds"},
    "minutes": {"min", "mins", "minute", "minutes"},
    "hours": {"h", "hr", "hrs", "hour", "hours"},
}


def unit_from_name(column: str) -> str | None:
    """The unit a column name states, such as "minutes" for `treat_min`; None if it states none."""

    words = _name_words(column)
    matches = [unit for unit, names in UNIT_WORDS.items() if words & names]
    return matches[0] if len(matches) == 1 else None


def default_duration_column(frame: pd.DataFrame, candidates: list[str]) -> str | None:
    """The numeric column most likely to hold durations, for the initial selection.

    Prefers a column whose name says it is a duration (for example `treat_min` or `service_sec`)
    and skips identifiers (names such as `visit_id`, or unique whole numbers in sequence).
    The user can always pick another column.
    """

    if not candidates:
        return None
    # A duration name wins over the value check: millisecond durations are often unique whole
    # numbers above 100,000, just like serial numbers.
    named = [
        c for c in candidates if _name_words(c) & DURATION_WORDS and not _name_words(c) & IDENTIFIER_WORDS
    ]
    if named:
        return named[0]
    others = [c for c in candidates if not _is_identifier(frame, c)]
    return others[0] if others else candidates[0]
