"""The event log: every change the engine makes, in order, as JSON lines."""
import json

KINDS = ("receive", "hold", "ship", "release", "adjust", "extend")


class Event:
    __slots__ = ("seq", "ts", "kind", "data")

    def __init__(self, seq, ts, kind, data):
        self.seq = seq
        self.ts = ts
        self.kind = kind
        self.data = data

    def as_dict(self):
        return {"seq": self.seq, "ts": self.ts, "kind": self.kind, "data": self.data}

    def line(self):
        return json.dumps(self.as_dict(), sort_keys=True, separators=(",", ":"))

    def __eq__(self, other):
        return isinstance(other, Event) and self.as_dict() == other.as_dict()

    def __repr__(self):
        return "Event(%d, %s)" % (self.seq, self.kind)


class EventLog:
    def __init__(self):
        self.events = []

    def __len__(self):
        return len(self.events)

    def __iter__(self):
        return iter(self.events)

    def append(self, ts, kind, data):
        if kind not in KINDS:
            raise ValueError("unknown event kind %r" % kind)
        if self.events and ts < self.events[-1].ts:
            raise ValueError("events must not go back in time")
        event = Event(len(self.events) + 1, ts, kind, json.loads(json.dumps(data)))
        self.events.append(event)
        return event

    def lines(self):
        return [event.line() for event in self.events]

    @staticmethod
    def parse(lines):
        """Events from JSON lines.

        Blank lines are skipped. A line whose seq was already read is a duplicate delivery: it is
        skipped when it is identical to the first one and raises ValueError when it differs. Apart
        from duplicates, seq must go up by exactly one from 1, and ts must never decrease.
        """
        events, by_seq = [], {}
        for raw in lines:
            raw = raw.strip()
            if not raw:
                continue
            row = json.loads(raw)
            event = Event(int(row["seq"]), int(row["ts"]), row["kind"], row["data"])
            if event.kind not in KINDS:
                raise ValueError("unknown event kind %r" % event.kind)
            if event.seq in by_seq:
                if by_seq[event.seq] != event:
                    raise ValueError("two different events with seq %d" % event.seq)
                continue
            if event.seq != len(events) + 1:
                raise ValueError("seq %d out of order" % event.seq)
            if events and event.ts < events[-1].ts:
                raise ValueError("event %d goes back in time" % event.seq)
            by_seq[event.seq] = event
            events.append(event)
        return events
