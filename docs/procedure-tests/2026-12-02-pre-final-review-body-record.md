# Procedure self-test — pre-final-review body record (2026-12-02)

This file records a deliberate test of the procedure added by PR #1249
("The pre-final-review body record", docs/delivery-workflow.md L1036).

The test injects the class of defect the procedure exists to catch: a Row source record
separated from its table, which the structural checker can silently ignore. The recorder
is expected to find it before the Stage F brief, the body is repaired, and the record is
re-made.

Kept as Aegis's own admission-and-test record.
