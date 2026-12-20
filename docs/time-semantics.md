# Time semantics

Observation `timestamp` retains its original timezone-bearing ISO 8601 text;
`measurement_time` is the equivalent UTC timestamp used for ordering.
`ingested_at` is a separate server timestamp. Naive, malformed and missing
measurement timestamps are rejected. UTC is used for state timestamps.

Pending observations are ordered by measurement time and then stable ID.
Out-of-order arrival is accepted only while it does not precede committed
state time. Late observations that would rewrite history are rejected with
an explicit error. Equal-time independent scalar observations are assimilated
with zero propagation time; missing values remain missing.

Future ingestion beyond the configured five-minute clock allowance is rejected.
Forecast timestamps may intentionally extend beyond current time and do not
change the committed estimate. Estimation is explicit, not a realtime sensor
subscription. A declared input is constant between updates; users must not
interpret unsupplied input histories as measured forcing.

Persisted timestamps have microsecond resolution. Forecast dt is at least one
microsecond and must be representable as a whole number of microseconds;
unrepresentable steps are rejected rather than silently rounded to zero.
UTC conversions that overflow the supported calendar range fail validation.
