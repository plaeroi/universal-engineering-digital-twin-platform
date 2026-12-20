# universal-engineering-digital-twin-platform v0.1.0

Experimental preview for local use. Replay synthetic observations and estimate thermal, mechanical and electrical model states in a local digital twin.

## Try the release

Use Python 3.14 in an activated virtual environment. Start at the root of a fresh source checkout. The commands below target the core example. See the README for additional interfaces and platform requirements.

~~~shell
python -m pip install -e "./backend[dev]"
python examples/science.py
~~~

## Verification

66 backend and 12 UI tests passed on synthetic systems. These results come from local Windows verification. They exclude hosted CI for this release. No physical validation or security certification is claimed.

## Operating limits and security

Run one local backend per database. Keep real telemetry and credentials out of examples. No physical commissioning is implied. Follow the private reporting guidance in SECURITY.md. Remove credentials, local paths and proprietary inputs from reproductions.

## Further work

Evaluate replay against independently sourced observations.
