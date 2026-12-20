# Historical replay

Replay starts from the initial persisted state and applies estimated events
in their committed sequence. Each event carries timestamp, input, process
noise, gating configuration and observation snapshot. The twin's exact model
version and parameter snapshot are required; an unavailable version fails
rather than silently upgrading. Generated replay IDs are metadata; numerical
state and covariance are the deterministic quantities compared.

Each replay compares state and covariance against persisted originals with
zero relative tolerance and a caller-declared absolute tolerance (default
1e-10). A match is a reproducibility result, never a scientific PASS label.
Replay does not rewrite the live twin or insert late observations. Timeline
controls inspect persisted states without inventing intermediate values.

Replay runs inside a transaction. An interruption rolls back replay metadata;
retry recomputes from immutable inputs. This local v0.1 approach provides
atomic restart, not resumable distributed replay checkpoints. No model
upgrades or smoothing of late data are implemented.
