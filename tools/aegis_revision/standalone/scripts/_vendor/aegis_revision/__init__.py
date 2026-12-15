"""Automatic revision enforcement for Aegis.

The package is standard-library only. State lives in a host-owned SQLite
database outside every checkout; the guard never creates or resets it.
"""

__version__ = "0.1.0"
SCHEMA_EVENT = "aegis.revision-event/1"
SCHEMA_DECISION = "aegis.revision-decision/1"
SCHEMA_PROOF = "aegis.revision-live-proof/1"
SCHEMA_POLICY = "aegis.revision-policy/1"
