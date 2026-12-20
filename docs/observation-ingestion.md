# Observation ingestion

POST JSON batches containing `observations` and an `idempotency_key`. Each
observation declares source, variable, numeric value or null, unit, timestamp,
positive measurement standard deviation (`uncertainty`), quality and optional
string provenance. Stable caller IDs are optional; generated IDs are UUIDs.
The original record is persisted alongside canonical values and provenance.

Reusing the same key with identical content returns the original result without
another state update. Reusing it with changed content fails. Duplicate IDs
fail atomically. Arrival order does not determine update order. See
[time semantics](time-semantics.md) for late data policy.

The first state variable is the supported scalar observable for each model.
Unknown variables and incompatible units are rejected. Quality flags are
VALID, SUSPECT, MISSING, REJECTED, OUT_OF_RANGE and UNSUPPORTED. Only eligible
nonnull values update the filter; other observations produce prediction-only
steps and retain their original quality. SUSPECT is eligible and remains
subject to the configured NIS gate; it is not silently granted certainty.

CSV uses the observation field names as headers, UTF-8 encoding, and the
`Idempotency-Key` HTTP header. Numeric cells are parsed as numbers, never
evaluated as formulas. CSV export to spreadsheets is not implemented; text
provenance must be escaped if a downstream system later exports it to a sheet.
Batch limits apply equally to JSON and CSV. Synthetic streams are finite,
explicitly generated examples with known forcing and declared noise.
