"""Timestamps. Inside the engine a moment is an integer number of seconds since the Unix epoch (UTC)."""
import datetime as dt
import re

_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:\d{2})$")


def parse_ts(text):
    """'2024-03-01T09:30:00+05:30' -> epoch seconds. Seconds are optional, 'Z' means UTC.

    A timestamp without an offset, or in any other shape, raises ValueError.
    """
    if not isinstance(text, str) or not _ISO.match(text.strip()):
        raise ValueError("bad timestamp: %r" % (text,))
    text = text.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    moment = dt.datetime.fromisoformat(text)
    return int(moment.timestamp())


def local_day(epoch, offset_minutes):
    """Calendar date 'YYYY-MM-DD' of the moment on a clock running at UTC + offset_minutes."""
    moment = dt.datetime.fromtimestamp(epoch, dt.timezone.utc)
    return (moment + dt.timedelta(minutes=offset_minutes)).date().isoformat()


def format_ts(epoch):
    """Epoch seconds -> 'YYYY-MM-DDTHH:MM:SSZ'."""
    return dt.datetime.fromtimestamp(epoch, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
