# Prospective research archive

A retrospective replay can change when data or software are revised. This archive keeps the first forecast exactly as the service recorded it. Only a first version that passes the timing and provenance checks can qualify for a prospective comparison. **Eligible means recorded in time. It says nothing about forecast accuracy.**

## Reading a record

- `origin` is the final date of the supplied calendar. `cutoff` is the model’s reported last training date. The archive checks that this date is no later than the origin. `snapshot_built_at` records when the input was assembled.
- `issued_at` is the local machine’s actual sealing time in Asia/Kathmandu, with the UTC offset. The caller cannot supply this value. `deadline` is an exclusive upper bound.
- `experimental` contains only the current origin’s three probabilities per observation, ordered down, unchanged and up. `series` holds any companion numeric series for the same origin. No historical predictions, outcomes, simulations or scoring are imported.
- `input_sha256` identifies the exact snapshot bytes. `source_revision` and `source_hashes` identify the source material declared in that snapshot. `metadata` and `series_metadata` retain available method, protocol and dependency identifiers.
- `train_sha256` and `net_sha256` identify the scripts beside the archive code at the time of issue. An absent file produces null. `model_version` is a short fingerprint of these checksums, method metadata and probability order. It does not establish which code was actually run. `version` counts distinct submissions for a single origin.
- `record_sha256` identifies the whole record except the checksum itself. `previous_sha256` identifies the preceding record across all dates. `first_sha256` is null on the first issue and points to it on each revision.

## Timing and corrections

The study accepts a first issue before **10:30 Kathmandu time on the following calendar day**. This conservative research rule does not extend over holidays or weekends. It is independent of exchange opening schedules. A documented earlier observation boundary can shorten this limit. The application must supply that earlier limit if outcomes could become available sooner. The guard checks the clock again after writing and syncing the temporary file.

| Status | Interpretation |
|---|---|
| `on_time` | The first record preceded the deadline and passed the required provenance checks. Only this status has `eligible=true`. |
| `late` | The first submission arrived at or after the deadline. It remains visible for audit only. |
| `unverified` | Required evidence was incomplete, including a snapshot build timestamp at or after 15:00 on the origin date, a source revision, a training cutoff or a method protocol identifier. |
| `revision` | A distinct submission arrived for an existing origin. It cannot replace or qualify the first version, even if the first version was late or incomplete. |

A repeated identical payload returns its existing record. The archive rejects an origin older than the latest archived origin, a forecast dated differently from its snapshot, a future training cutoff, a future origin, an incompatible source revision or input checksum, invalid probabilities, and nonfinite companion values. It never loops over historical dates to create earlier issues. The archive cannot determine whether the supplied source itself omitted sessions, omitted changes or had already been revised.

## Service interface

`forecast.ledger.issue(tape, forecast, extra=None, *, directory=DEFAULT_DIR, deadline=None)` records the latest origin in `forecast/issued/` by default. This call writes a record only when the submission is new. For exact hash matching, supply the original snapshot bytes or the parsed dictionary in the order saved by the compact snapshot writer. Forecast and optional companion inputs are parsed dictionaries. The optional companion contains `asof`, `input_sha256`, and `predictions` keyed by origin. A supplied deadline must have an explicit time zone. The archive does not create issues automatically on import, read or test.

`records(directory=DEFAULT_DIR)` checks the chain and returns all versions in issue order. `summary(directory=DEFAULT_DIR)` returns counts of records, distinct origins, on-time, late and unverified issues, revisions and a compact description of the last record. A revision can be the most recent record even when its first issue qualified. Comparisons should count each eligible record once and keep replay results separate.

## Integrity and limits

The writer syncs a temporary file, makes it read-only on POSIX systems and atomically creates a numbered hard link without overwriting an existing record. A concurrent loser reads the chain again. The filesystem must support same-directory hard links. Preserve the complete numbered sequence.

Readers verify checksums, continuity, revision links and eligibility. These are local integrity checks. They cannot independently attest the machine clock, catch deletion of the entire tail without an external copy of the last digest, or prevent an administrator from rewriting the archive and recomputing all hashes. No third party certifies the timestamp.

Run `python -B forecast/test_ledger.py -q` from the project root. The tests use synthetic observations, temporary directories and controlled clocks. They do not publish records into the real archive.
