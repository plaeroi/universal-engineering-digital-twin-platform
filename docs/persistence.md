# Persistence and transactions

SQLite schema migration 1 creates `migrations`, `records`, and `batches`.
`records` stores schema-versioned JSON keyed by `(kind,id)`, with an
autoincrement database sequence and an indexed twin association. Kinds include
asset, twin, model, observation, state, prediction, event, replay and provenance.
`batches` has primary key `(twin_id,key)` and stores a request digest and result.
JSON serialization rejects nonfinite persisted values.

WAL journaling and a five-second busy timeout support local readers. A process
RLock and BEGIN IMMEDIATE serialize write operations. An observation batch,
its provenance, event and idempotency result commit together; a failed item
rolls back the whole batch. Assimilation states and corresponding events also
commit together. SQL parameters carry user values; identifiers never become
filesystem paths or SQL expressions. Event UPDATE and DELETE operations are
blocked by SQLite triggers.

One application instance owns a database. SQLite locking is not a distributed
ownership lease; do not deploy multiple backend workers against one database.
Use a SQLite-aware backup or stop the server before copying files. The initial
migration is idempotent on restart. Upgrade migration testing beyond schema 1
is future work. Retention is bounded by rejection, not automatic data deletion.
