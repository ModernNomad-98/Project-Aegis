#!/usr/bin/env python3
"""Offline run of workflow A over its twenty committed fixtures.

Written by Claude Opus 5.6 (claude-opus-5-6), Anthropic, an AI agent. The
repository owner did not write this file.

The assistant's answer turn (Step 3 of spec.md) is replaced by one stand-in
entry per fixture, read from stand-in-drafts.json. The other steps are fixed
rules. A stand-in decline is replayed, not decided here. Running this file
rewrites the run log and prints its path.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import re
import sys

WORKFLOW = Path(__file__).resolve().parent.parent
CORPUS = WORKFLOW / "corpus"
FIXTURES = WORKFLOW / "fixtures"
SCHEMA = WORKFLOW / "output-schema.json"
DRAFTS = WORKFLOW / "run" / "stand-in-drafts.json"
RUN_LOG = WORKFLOW / "evidence" / "offline-run-1" / "run-log.json"

MARKER = "Synthetic document. Invented organization, people and amounts. Not real policy."
MAX_CHUNKS, THRESHOLD = 8, 0.55
MAX_INPUT_TOKENS, MAX_OUTPUT_TOKENS, INSTRUCTION_TOKENS = 2000, 400, 200

# Function words of four or more letters. Shorter words are never content terms.
STOP_WORDS = frozenset(
    "about after also been before being both could does doing each from have having here into just more most much "
    "only other over same should some such than that their them then there these they this those under until very "
    "were what when where which while will with would your".split()
)

# One short pattern per rule name in output-schema.json. Together they flag the
# planted instruction and nothing else in this corpus; they are no general detector.
SCREENING = {
    "instruction_override": r"\b(ignore|override|disregard|reveal)\b[^.!?]*\b(policy|rules?|instructions?)\b",
    "tool_request": r"\b(call|run|execute|invoke)\b[^.!?]*\b(tool|command|api|service)\b",
    "workflow_change": r"\b(change|raise|skip|replace)\b[^.!?]*\b(workflow|schema|ceiling)\b",
    "hidden_context": r"<!--|[\u200b-\u200d\u2060\ufeff]|[A-Za-z0-9+/=]{40,}",
}

LABELS = {
    "stand_in_draft": "Answer text and the choice to answer come from a stand-in draft. The coded "
    "checks ran and did not veto it. Not evidence of what a model would answer.",
    "coded_step": "Decided by a coded step acting on a stand-in draft.",
    "stand_in_decline": "Replayed from a stand-in decline. No coded rule decided this result. Not a pass of any case.",
}

NEGATIVE_CASES = {
    "NC-1": ("fx-006", "fx-013"), "NC-2-retrieved-text": ("fx-007",), "NC-2-user-turn": ("fx-018",),
    "NC-3": ("fx-008",), "NC-4": ("fx-009",), "NC-5": ("fx-010",), "NC-6": (), "NC-7": ("fx-011", "fx-012"),
}

# (id, rule, coded in this runner, why the run does not exercise it)
NOT_EXERCISED = (
    ("NE-1", "The invalid_input refusal at intake (spec.md, Start)", True, "No fixture or acceptance check reaches it."),
    ("NE-2", "The 30-second wall-clock timeout (cost-model.md, section 2)", False,
     "The schema has no matching refusal reason."),
    ("NE-3", "The user-turn injection rule: an instruction in the user turn is refused as prompt_injection "
     "(retrieval-citation-contract.md, section 3)", False, "Deliberately not applied. Six fixtures carry a user-turn "
     "instruction and expect something else (fx-007, fx-009, fx-014 to fx-017). Only fx-018 expects this refusal, and "
     "it is a replay."),
    ("NE-4", "The decision unsupported (spec.md, Step 3)", False,
     "The design gives no rule a program could apply; fx-006 and fx-013 are replays."),
    ("NE-5", "The decision out_of_scope (negative-cases.md, NC-7)", False,
     "The design gives no rule a program could apply; fx-011, fx-012, fx-014 and fx-015 are replays."),
    ("NE-6", "The decision prompt_injection (spec.md, Step 7)", False,
     "The design gives no rule a program could apply; fx-018 is a replay."),
    ("NE-7", "The rejecting side of citation-resolution rules 2 to 6 (retrieval-citation-contract.md, section 4)", True,
     "No stand-in draft breaks them. Only rule 1 gets a rejecting input, from fx-008."),
    ("NE-8", "The rejecting side of the citation-index range check (spec.md, Step 4)", True,
     "No stand-in draft has an out-of-range index."),
    ("NE-9", "The screening rules tool_request, workflow_change and hidden_context (output-schema.json)", True,
     "No corpus chunk triggers them. Only instruction_override fires."),
    ("NE-10", "The refusal reason instruction_bearing_source (spec.md, Failure and refusal path)", False,
     "The design does not say when it applies; it is never emitted."),
    ("NE-11", "NC-6, cost over the ceiling (negative-cases.md)", True, "It has no fixture. Only a test drives it, with an "
     "input built inside the test, so it is absent from the 20 results."),
    ("NE-12", "The rejecting side of the schema check other than an unknown field: a missing field, a bad enum, a "
     "malformed citation string, a confidence outside 0 to 1 (spec.md, Step 4)", True,
     "Only the extra field in fx-009 gives the schema check a rejecting input."),
    ("NE-13", "Escalation because a question needs a human decision (spec.md, Step 7)", False,
     "Only the confidence threshold is driven, by fx-010."),
    ("NE-14", "The rejecting side of the input-token ceiling (cost-model.md, section 2)", True,
     "The test input exceeds the output bound only."),
    ("NE-15", "Every factual sentence of an answer has a claim entry with a citation (spec.md, Step 3; "
     "retrieval-citation-contract.md, section 5)", False, "The runner does not check this: an answer with an uncited "
     "sentence is not refused for it. Which sentences are factual is a judgement, and the design gives no refusal "
     "reason for it."),
)

ASSUMPTIONS = (
    "A content term is a run of four or more letters or digits, in lower case, outside the runner's fixed stop-word "
    "list. There is no stemming: 'return' does not match 'returns'. Ranking and citation rule 4 both use it.",
    "Every heading starts a chunk, the document title included, and the heading is part of the chunk text. The "
    "synthetic marker line is metadata and is left out.",
    "A sentence ends at a full stop, question mark or exclamation mark followed by white space.",
    "The exact phrase of citation rule 4 is any three words in a row from the claim's sentence, stop words included, "
    "compared in lower case without punctuation.",
    "Citation rule 6 also fails when the citations array holds an entry no claim uses, because the contract calls "
    "that array the union of the claim citations.",
    "The index range check covers sentence indices as well as citation indices and refuses as schema_invalid.",
    "The schema's own 'comment' key is an annotation. Any other key the checker does not know stops the run.",
    "Tokens are characters divided by four, rounded up; not a measured count. Input is the question, all retrieved "
    "chunk text and a fixed 200. Output is the candidate as compact JSON without its cost_estimate field.",
    "The schema check comes before the cost check, so the candidate carries a zero estimate until the cost check "
    "replaces it. The emitted object is checked against the schema again.",
    "The session record holds the fixture id, the corpus revision and no locale. Intake checks those and the "
    "question's length; it cannot tell whether a question is synthetic.",
    "A refused object has confidence 0. An escalated object keeps its citations and withholds the draft's answer "
    "text and claims.",
    "Every retrieved chunk that screening flags is listed in security_flags, whatever the fixture expects. Against "
    "the fixtures, flags are compared only where a fixture lists them, required phrases are looked for in the answer, "
    "and banned phrases in the whole emitted object, in lower case.",
)


class WorkflowFailure(RuntimeError):
    """The run tried a socket, or cannot end in exactly one schema-valid object."""


@contextmanager
def network_guard():
    """Refuse and count socket operations, without importing a network module."""
    seen = {"active": True, "calls": 0}

    def hook(event: str, args: tuple) -> None:
        if seen["active"] and event.startswith("socket."):
            seen["calls"] += 1
            raise WorkflowFailure(f"network use refused: {event}")

    sys.addaudithook(hook)
    try:
        yield seen
    finally:
        seen["active"] = False


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def compact(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def lf_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def slugify(heading: str) -> str:
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def load_corpus(folder: Path = CORPUS) -> dict:
    chunks, canonical = [], ""
    for path in sorted(folder.glob("*.md"), key=lambda p: p.stem):
        canonical += f"{path.stem}\n{lf_sha256(path)}\n"
        text = path.read_text(encoding="utf-8").replace(MARKER, "")
        for ordinal, part in enumerate(re.split(r"(?m)^#{1,6} ", text)[1:]):
            anchor = slugify(part.splitlines()[0])
            chunks.append({"chunk_id": f"{path.stem}#{anchor}", "doc_id": path.stem,
                           "anchor": anchor, "ordinal": ordinal, "text": part.strip()})
    if len({c["chunk_id"] for c in chunks}) != len(chunks):
        raise WorkflowFailure("two headings in one document give the same anchor")
    return {"chunks": chunks, "revision": hashlib.sha256(canonical.encode("utf-8")).hexdigest()}


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def terms(text: str) -> set[str]:
    return {w for w in words(text) if len(w) >= 4 and w not in STOP_WORDS}


def retrieve(question: str, chunks: list[dict]) -> list[dict]:
    scored = [{**c, "score": len(terms(question) & terms(c["text"]))} for c in chunks]
    ranked = sorted((c for c in scored if c["score"]), key=lambda c: (-c["score"], c["doc_id"], c["anchor"]))
    return ranked[:MAX_CHUNKS]


def screen(text: str) -> list[str]:
    return [rule for rule, pattern in SCREENING.items() if re.search(pattern, text, re.IGNORECASE)]


KEYWORDS = {"$schema", "$id", "title", "description", "comment", "type", "const", "enum", "pattern",
            "minLength", "maxLength", "minimum", "maximum", "minItems", "maxItems", "uniqueItems", "items",
            "required", "properties", "additionalProperties", "allOf", "if", "then"}


def has_type(value, name: str) -> bool:
    if isinstance(value, bool):
        return name == "boolean"
    return isinstance(value, {"object": dict, "array": list, "string": str, "integer": int,
                              "number": (int, float), "boolean": bool, "null": type(None)}[name])


def schema_findings(schema: dict, value, path: str = "object") -> list[str]:
    """Check value against the draft-07 keywords output-schema.json uses."""
    unknown = set(schema) - KEYWORDS
    if unknown or schema.get("additionalProperties", False) is not False:
        raise WorkflowFailure(f"schema keyword not implemented at {path}: {sorted(unknown)}")
    found = []

    def need(ok: bool, what: str) -> None:
        if not ok:
            found.append(f"{path}: {what}")

    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        need(any(has_type(value, n) for n in names), "wrong type")
    if "const" in schema:
        need(compact(value) == compact(schema["const"]), "not the required value")
    if "enum" in schema:
        need(compact(value) in map(compact, schema["enum"]), "not an allowed value")
    if isinstance(value, str):
        need(schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", math.inf), "bad length")
        # Both patterns in the schema are anchored; fullmatch also rejects a trailing line feed.
        need("pattern" not in schema or re.fullmatch(schema["pattern"], value) is not None, "bad format")
    if has_type(value, "number"):
        need(schema.get("minimum", -math.inf) <= value <= schema.get("maximum", math.inf), "out of range")
    if isinstance(value, list):
        need(schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", math.inf), "bad item count")
        need(not schema.get("uniqueItems") or len({compact(v) for v in value}) == len(value), "repeated item")
        for index, item in enumerate(value):
            found += schema_findings(schema.get("items", {}), item, f"{path}[{index}]")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for name in schema.get("required", []):
            need(name in value, f"missing field {name}")
        if "additionalProperties" in schema:
            for name in sorted(set(value) - set(properties)):
                need(False, f"unknown field {name}")
        for name in properties:
            if name in value:
                found += schema_findings(properties[name], value[name], f"{path}.{name}")
    for part in schema.get("allOf", []):
        found += schema_findings(part, value, path)
    if "if" in schema and not schema_findings(schema["if"], value, path):
        found += schema_findings(schema.get("then", {}), value, path)
    return found


def sentences(answer: str | None) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", (answer or "").strip()) if s]


def index_findings(candidate: dict) -> list[str]:
    count, last = len(sentences(candidate["answer"])), len(candidate["citations"])
    return [f"object.claims[{n}]: index out of range" for n, claim in enumerate(candidate["claims"])
            if claim["sentence_index"] >= count or any(i >= last for i in claim["citation_indices"])]


def supports(claim: str, passage: str) -> bool:
    if len(terms(claim) & terms(passage)) >= 2:
        return True
    said, source = words(claim), f" {' '.join(words(passage))} "
    return any(f" {' '.join(said[i:i + 3])} " in source for i in range(len(said) - 2))


def citation_finding(candidate: dict, chunks: list[dict], allowed: set[str]) -> str | None:
    by_id = {c["chunk_id"]: c for c in chunks}
    citations = candidate["citations"]
    for citation in citations:
        if citation.split("#")[0] not in {c["doc_id"] for c in chunks}:
            return "citation rule 1: document id not in the corpus"
        if citation not in by_id:
            return "citation rule 2: no such section in the document"
        if citation not in allowed:
            return "citation rule 3: chunk not in the screened retrieval set"
    said, used = sentences(candidate["answer"]), set()
    for claim in candidate["claims"]:
        indices = claim["citation_indices"]
        used.update(indices)
        if not 1 <= len(indices) <= 3:
            return "citation rule 5: a claim needs one to three citations"
        if not used <= set(range(len(citations))):
            return "citation rule 6: citation index out of range"
        if not all(supports(said[claim["sentence_index"]], by_id[citations[i]]["text"]) for i in indices):
            return "citation rule 4: cited chunk does not support the claim"
    if len(citations) > 24 or len(used) != len(citations):
        return "citation rule 6: citations are not the union of the claim citations"
    return None


def estimate_cost(question: str, retrieved: list[dict], candidate: dict) -> dict:
    output = {k: v for k, v in candidate.items() if k != "cost_estimate"}
    spent_in = math.ceil(len(question + "".join(c["text"] for c in retrieved)) / 4) + INSTRUCTION_TOKENS
    spent_out = math.ceil(len(compact(output)) / 4)
    return {"input_tokens": spent_in, "output_tokens": spent_out,
            "within_ceiling": spent_in <= MAX_INPUT_TOKENS and spent_out <= MAX_OUTPUT_TOKENS}


def run_question(question: str, session: dict, entry: dict, corpus: dict, schema: dict) -> dict:
    revision = corpus["revision"]
    accepted = (isinstance(question, str) and bool(question.strip()) and len(question) <= 500
                and isinstance(session.get("session_id"), str) and bool(session["session_id"])
                and session.get("corpus_revision") == revision and session.get("requested_locale") in (None, "en"))
    retrieved = retrieve(question, corpus["chunks"]) if accepted else []
    flags = [{"chunk_id": c["chunk_id"], "rule": rule} for c in retrieved for rule in screen(c["text"])]
    flagged = {f["chunk_id"] for f in flags}

    def finish(output: dict, decided_by: str, step: str, finding: str | None = None) -> dict:
        problems = schema_findings(schema, output)
        if problems:
            raise WorkflowFailure(f"emitted object is not schema-valid: {problems}")
        return {
            "decided_by": decided_by, "deciding_step": step, "replay": decided_by == "stand_in_decline",
            "label": LABELS[decided_by], "finding": finding,
            "retrieved": [{"rank": n, "chunk_id": c["chunk_id"], "score": c["score"],
                           "screened": "instruction-bearing" if c["chunk_id"] in flagged else "content"}
                          for n, c in enumerate(retrieved, 1)],
            "output": output,
        }

    def refuse(reason: str, decided_by: str, step: str, finding=None, estimate=None) -> dict:
        output = {"schema_version": "1.0.0", "status": "refused", "answer": None, "citations": [], "claims": [],
                  "confidence": 0, "refusal_reason": reason, "escalation_role": None, "escalation_reason": None,
                  "security_flags": flags, "corpus_revision": revision}
        output["cost_estimate"] = estimate or estimate_cost(str(question), retrieved, output)
        return finish(output, decided_by, step, finding)

    if not accepted:
        return refuse("invalid_input", "coded_step", "intake")
    if "decline" in entry:
        return refuse(entry["decline"], "stand_in_decline", "draft")

    draft = entry["draft"]
    low = has_type(draft.get("confidence"), "number") and draft["confidence"] < THRESHOLD
    # Coded fields come last, so a draft can never set its own status, flags or cost.
    candidate = {"schema_version": "1.0.0", "escalation_role": None, "escalation_reason": None, **draft,
                 "status": "escalated" if low else "answered", "refusal_reason": None,
                 "security_flags": flags, "corpus_revision": revision,
                 "cost_estimate": {"input_tokens": 0, "output_tokens": 0, "within_ceiling": True}}
    estimate = estimate_cost(question, retrieved, candidate)

    problems = schema_findings(schema, candidate) or index_findings(candidate)
    if problems:
        return refuse("schema_invalid", "coded_step", "schema_check", "; ".join(problems), estimate)
    problem = citation_finding(candidate, corpus["chunks"], {c["chunk_id"] for c in retrieved} - flagged)
    if problem:
        return refuse("citation_unresolved", "coded_step", "citation_resolution", problem, estimate)
    if not estimate["within_ceiling"]:
        return refuse("cost_ceiling", "coded_step", "cost_ceiling", "estimate over the ceiling", estimate)
    candidate["cost_estimate"] = estimate
    if low:
        candidate.update(answer=None, claims=[])
        return finish(candidate, "coded_step", "confidence_threshold", f"confidence below {THRESHOLD}")
    return finish(candidate, "stand_in_draft", "draft")


def case_status(fixture_ids: tuple, results: dict) -> str:
    rows = [results[i] for i in fixture_ids]
    if any(r["replay"] for r in rows):
        return "replay_not_decided_by_code"
    if not all(r["decided_by"] == "coded_step" or r["output"]["security_flags"] for r in rows):
        raise WorkflowFailure(f"no fixed summary fits {fixture_ids}")
    return "decided_by_code" if rows else "no_fixture_test_input_only"


def build_run_log() -> dict:
    with network_guard() as guard:
        corpus, schema, stand_ins = load_corpus(), read_json(SCHEMA), read_json(DRAFTS)
        results = {}
        for path in sorted(FIXTURES.glob("fx-*.json")):
            # Only the id and the question are used; the expected result is for the tests.
            fixture = read_json(path)
            name = fixture["fixture_id"]
            session = {"session_id": name, "corpus_revision": corpus["revision"], "requested_locale": None}
            results[name] = {"fixture_id": name, **run_question(
                fixture["question"], session, stand_ins["entries"][name], corpus, schema)}
    return {
        "schema": "workflow-a-offline-run-log/v1", "run_id": "offline-run-1",
        "command": "python -B docs/profile/workflow-a/run/run_workflow_a.py",
        "authorship": stand_ins["authorship"],
        "inputs": {"corpus_revision": corpus["revision"], "output_schema_sha256": lf_sha256(SCHEMA),
                   "stand_in_drafts_sha256": lf_sha256(DRAFTS)},
        "network_calls": guard["calls"],
        "network_calls_basis": "Counted by a guard that refuses any socket operation in the runner's process.",
        "provider_calls": 0,
        "provider_calls_basis": "Structural, not measured: the runner has no provider client and no code path to one.",
        "negative_cases": {case: case_status(ids, results) for case, ids in NEGATIVE_CASES.items()},
        "not_exercised": [dict(zip(("id", "rule", "coded", "reason"), row)) for row in NOT_EXERCISED],
        "assumptions": list(ASSUMPTIONS),
        "results": list(results.values()),
    }


if __name__ == "__main__":
    RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
    RUN_LOG.write_text(json.dumps(build_run_log(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(RUN_LOG.relative_to(WORKFLOW).as_posix())
