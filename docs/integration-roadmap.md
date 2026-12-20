# Integration roadmap

UEDTP owns time-indexed twin state, assimilation, uncertainty, history and replay.
It runs independently; no private source from another project is imported.

Future adapters should implement explicit versioned data contracts:

| Boundary | Adapter contract | Ownership outside UEDTP |
| --- | --- | --- |
| Open Engineering MCP | authenticated tool invocation to the public HTTP API | MCP connectivity |
| Engineering Semantic Layer | variable-name and unit mapping with declared conversion | semantic ontology |
| Engineering Workflow Engine | submit bounded ingest/estimate/predict/replay requests and receive IDs | general orchestration |
| Universal Engineering Artifact Bridge | export schema-versioned JSON observations and state records | artifact transport |
| Intelligent Compute Dispatcher | submit immutable forecast jobs and receive model-version-tagged results | compute placement |
| Engineering Verification & Validation Engine | read fixtures, evidence, uncertainty assumptions and results | independent verification classification |
| Universal Engineering Simulation Orchestrator | accept timestamped predicted state and declared observation mappings | solver execution |

An adapter must carry stable IDs, schema version, model version, canonical units,
measurement and ingestion timestamps, provenance, covariance interpretation and
idempotency key. Executable code, arbitrary filesystem paths and pickle payloads
are never a model registration mechanism. External simulation output remains an
observation or prediction with explicit provenance, not experimental truth.

Recommended v0.2 work: migration upgrade fixtures, multivariable asynchronous
observations, parameter uncertainty, independent model plug-in verification,
authentication before network deployment, storage retention/export, and broader
Python/browser compatibility coverage. Nonlinear estimation remains future work
until Jacobians and independent nonlinear fixtures are established.
