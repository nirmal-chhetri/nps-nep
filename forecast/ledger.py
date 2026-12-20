"""Append-only local research records. No fitting, scoring or network access."""
from datetime import date, datetime, time, timedelta
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import math
import os
import tempfile

DEFAULT_DIR = Path(__file__).resolve().parent / "issued"
NPT = ZoneInfo("Asia/Kathmandu")
SCHEMA = 1
ORDER = ["down", "flat", "up"]
_ENVELOPE = {"schema", "sequence", "version", "issued_at", "deadline", "status",
             "eligible", "payload_sha256", "first_sha256", "previous_sha256", "record_sha256"}


def _now():
    return datetime.now(NPT)


def _json(value, *, sort=True):
    return json.dumps(value, allow_nan=False, separators=(",", ":"),
                      sort_keys=sort).encode("utf-8")


def _digest(data):
    return sha256(_json(data)).hexdigest()


def _check(ok, msg):
    if not ok:
        raise ValueError(msg)


def _stamp(value):
    dt = value if isinstance(value, datetime) else datetime.fromisoformat(value)
    _check(dt.tzinfo is not None, "An explicit time zone is required")
    return dt.astimezone(NPT)


def _day(s):
    d = date.fromisoformat(s)
    _check(s == d.isoformat(), "Expected YYYY-MM-DD")
    return d


def _limit(origin):
    # A study deadline, never an inference that a market will actually open.
    return datetime.combine(_day(origin) + timedelta(days=1), time(10, 30), NPT)


def _numbers(v):
    if isinstance(v, dict):
        return bool(v) and all(isinstance(k, str) and _numbers(x) for k, x in v.items())
    if isinstance(v, list):
        return bool(v) and all(_numbers(x) for x in v)
    return type(v) in (int, float) and math.isfinite(v)


def _last(bundle, key, origin):
    _check(bundle["asof"] == origin, "Origin mismatch")
    stream = bundle[key]
    _check(stream and max(stream, key=_day) == origin, "Only the latest origin can be recorded")
    result = stream[origin]
    _check(isinstance(result, dict), "Expected a mapping of observations")
    return result


def _script_sha(name):
    path = Path(__file__).with_name(name)
    return sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _payload(tape, forecast, extra):
    if isinstance(tape, (bytes, bytearray)):
        raw = bytes(tape)
        tape = json.loads(raw)
    else:
        # Match the existing snapshot writer. Hash the exact byte stream if provided.
        raw = _json(tape, sort=False)
    fingerprint = sha256(raw).hexdigest()
    origin = tape["end"]
    _day(origin)
    cal = tape["cal"]
    _check(cal and cal[-1] == origin and sorted(set(cal)) == cal, "Invalid calendar end")
    for d in cal:
        _day(d)
    report = forecast["report"]
    _check(report["input_sha256"] == fingerprint, "Forecast snapshot hash mismatch")
    rev = tape.get("rev")
    _check(report.get("source_revision") == rev, "Source revision mismatch")
    fit = report.get("latest_fit", {})
    cutoff = fit.get("trained_through")
    if cutoff is not None:
        _check(_day(cutoff) <= _day(origin), "Future training cutoff")
    _check(fit.get("origin", origin) == origin and fit.get("last_origin", origin) == origin
           and fit.get("scored", 0) == 0, "Latest fit is inconsistent or has observed outcomes")
    _check(report.get("order", ORDER) == ORDER, "Unexpected probability order")
    exp = _last(forecast, "experimental", origin)
    _check(exp and fit.get("issued", len(exp)) == len(exp), "Missing experimental probabilities")
    for p in exp.values():
        _check(isinstance(p, list) and len(p) == 3 and _numbers(p) and
               all(0 <= x <= 1 for x in p) and abs(sum(p)-1) <= 2e-6,
               "Expected three probabilities summing to one")
    series, extra_meta = {}, {}
    if extra is not None:
        _check(extra["input_sha256"] == fingerprint, "Series snapshot hash mismatch")
        series = _last(extra, "predictions", origin)
        _check(not series or _numbers(series), "Series must contain finite numbers")
        extra_meta = {k: extra[k] for k in ("version", "protocol_sha256", "model_sha256",
                                            "target", "units", "versions") if k in extra}
    # Select only the current cross-section. No preceding forecast or outcome is copied.
    data = dict(origin=origin, cutoff=cutoff, input_sha256=fingerprint,
                source_revision=rev, source_hashes=tape.get("hashes", []),
                snapshot_built_at=tape.get("built"), order=ORDER,
                experimental=exp, series=series, series_metadata=extra_meta,
                metadata={k: report[k] for k in ("protocol_sha256", "extension_sha256",
                          "versions", "version", "target", "model_sha256") if k in report})
    data["train_sha256"] = _script_sha("train.py")
    data["net_sha256"] = _script_sha("net.py")
    # This identifies the local method bundle without changing for each day.
    version = {k: data[k] for k in ("train_sha256", "net_sha256", "metadata",
                                     "series_metadata", "order")}
    data["model_version"] = "v1-" + _digest(version)[:16]
    return json.loads(_json(data))


def _status(data, issued, deadline, version):
    day = _day(data["origin"])
    _check(issued.date() >= day, "Cannot archive a future origin")
    _check(deadline <= _limit(data["origin"]), "The study deadline cannot be extended")
    built = data["snapshot_built_at"]
    if built:
        built = _stamp(built)
        _check(built <= issued and built.date() >= day, "Inconsistent snapshot timestamp")
    if version > 1:
        return "revision"
    if issued >= deadline:
        return "late"
    # Require both a post-session build and identifiable provenance for prospective credit.
    if (not built or built < datetime.combine(day, time(15), NPT)
            or not data["source_revision"] or not data["cutoff"]
            or not data["metadata"].get("protocol_sha256")):
        return "unverified"
    return "on_time"


def records(directory=DEFAULT_DIR):
    """Read and validate the complete local chain. A missing archive starts empty."""
    root = Path(directory)
    if not root.exists():
        return []
    _check(root.is_dir(), "The archive path is not a directory")
    rows = []
    prev = first = None
    for seq, path in enumerate(sorted(root.glob("*.json")), 1):
        _check(path.name == f"{seq:09d}.json" and not path.is_symlink(),
               "Unexpected file or missing sequence in research archive")
        raw = path.read_bytes()
        r = json.loads(raw)
        _check(raw == _json(r), "Record is not in its sealed representation")
        signature = r.pop("record_sha256")
        _check(_digest(r) == signature, "Research record checksum mismatch")
        r["record_sha256"] = signature
        _check(_digest({k: v for k,v in r.items() if k not in _ENVELOPE}) == r["payload_sha256"],
               "Research payload checksum mismatch")
        _check(r["schema"] == SCHEMA and r["sequence"] == seq and
               r["previous_sha256"] == (prev and prev["record_sha256"]), "Broken archive chain")
        issued = _stamp(r["issued_at"])
        if prev:
            _check(r["origin"] >= prev["origin"] and issued >= _stamp(prev["issued_at"]),
                   "Archive time or origin regressed")
        same = prev and r["origin"] == prev["origin"]
        version = prev["version"] + 1 if same else 1
        _check(r["version"] == version and
               r["first_sha256"] == (first["record_sha256"] if same else None),
               "Broken revision chain")
        if not same:
            first = r
        status = _status(r, issued, _stamp(r["deadline"]), version)
        _check(r["status"] == status and r["eligible"] is (status == "on_time"),
               "Incorrect research status")
        rows.append(r)
        prev = r
    return rows


def _publish(root, record):
    # Write, sync and close a private file. Link without replacement so concurrent
    # processes cannot overwrite a winner or expose a partially written record.
    fd, name = tempfile.mkstemp(dir=root, prefix=".sealing-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(_json(record))
            f.flush()
            if hasattr(os, "fchmod"):
                os.fchmod(f.fileno(), 0o444)
            os.fsync(f.fileno())
        if record["eligible"] and _now() >= _stamp(record["deadline"]):
            return False
        try:
            os.link(name, root / f"{record['sequence']:09d}.json")
        except FileExistsError:
            return False
        if hasattr(os, "O_DIRECTORY"):
            directory_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        return True
    finally:
        os.unlink(name)


def issue(tape, forecast, extra=None, *, directory=DEFAULT_DIR, deadline=None):
    """Seal the latest origin once. Repeated identical submissions are idempotent."""
    data = _payload(tape, forecast, extra)
    fingerprint = _digest(data)
    origin = data["origin"]
    horizon = _limit(origin) if deadline is None else _stamp(deadline)
    _check(horizon <= _limit(origin), "The study deadline cannot be extended")
    root = Path(directory)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    while True:
        chain = records(root)
        last = chain[-1] if chain else None
        _check(not last or origin >= last["origin"], "No historical backfill")
        group = [r for r in chain if r["origin"] == origin]
        for old in group:
            if old["payload_sha256"] == fingerprint:
                return old
        issued = _now()
        _check(not last or issued >= _stamp(last["issued_at"]), "Clock moved backwards")
        version = len(group) + 1
        if group:
            horizon = _stamp(group[0]["deadline"])
        status = _status(data, issued, horizon, version)
        record = dict(data, schema=SCHEMA, sequence=len(chain)+1, version=version,
                      issued_at=issued.isoformat(), deadline=horizon.isoformat(),
                      status=status, eligible=status == "on_time",
                      payload_sha256=fingerprint,
                      first_sha256=group[0]["record_sha256"] if group else None,
                      previous_sha256=last["record_sha256"] if last else None)
        record["record_sha256"] = _digest(record)
        if _publish(root, record):
            return record


def summary(directory=DEFAULT_DIR):
    """Return only counts and the last record's provenance, without model outputs."""
    rows = records(directory)
    latest = None
    if rows:
        r = rows[-1]
        latest = {k: r[k] for k in ("origin", "issued_at", "deadline", "status",
                                    "eligible", "version", "record_sha256", "model_version")}
        latest.update(experimental_count=len(r["experimental"]), series_count=len(r["series"]))
    result = {name: sum(r["status"] == name for r in rows)
              for name in ("on_time", "late", "unverified")}
    result.update(records=len(rows), origins=sum(result.values()),
                  revisions=sum(r["version"] > 1 for r in rows), latest=latest)
    return result
