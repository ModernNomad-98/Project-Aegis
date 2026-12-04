# Prohibited-identifier fixtures (CP-09)

These files are **synthetic inputs only** for
`scripts/tests/test_check_prohibited_identifiers.py`, which drives
`scripts/ci/check_prohibited_identifiers.py` against a temporary git
repository. They are not a production config and must never be replaced with
real values.

## Synthetic-only conventions, per class

| Class | Kind | Convention | Example in these fixtures |
| --- | --- | --- | --- |
| `consumer-product` | `literal` | Every product token starts with `SYNTHETIC`; hyphenated form. | `SYNTHETIC-PRODUCT-OMEGA` |
| `consumer-pr` | `number` | A five-digit placeholder number that only appears beside a public number context (`#`, `PR`, `pull/`, `pull request`, GitHub `/pull/N`). | `99999` |
| `personal-name` | `name` | A multi-token placeholder whose first token is `Synthetic`. | `Synthetic Person Alpha` |
| `private-contact` | `literal` | Tokens start with `SYNTHETIC`; every address uses the reserved `example.invalid` domain. | `SYNTHETIC.PERSON@example.invalid`, `SYNTHETIC-PRIVATE-PATH`, `SYNTHETIC-ACCOUNT-12345` |

Rules for any future fixture:

1. Every prohibited literal starts with `SYNTHETIC` (the number class uses
   the synthetic range above).
2. Every email address ends with `example.invalid`; no other mail domain is
   allowed.
3. Never copy a real product name, person's name, email, filesystem path or
   account id into this directory.
4. Keep near-miss controls visibly different: a suffixed product, a plural
   name, a different `#` number, and a bare number are all expected clean.

## Files

| File | Purpose |
| --- | --- |
| `config.json` | Four synthetic classes used by every test case. |
| `commit-dirty-message.txt` | Dirty commit message: product, `#` number, name and address. |
| `commit-dirty-author.json` | Dirty author/committer name and address. |
| `commit-clean-message.txt` | Clean commit message. |
| `commit-clean-author.json` | Clean author/committer identity. |
| `commit-variant-messages.json` | NFKC, case and zero-width variants of `SYNTHETIC-PRODUCT-OMEGA`. |
| `pr-dirty.json` | Dirty PR title, body, head ref and author login. |
| `pr-clean.json` | Clean PR title, body, head ref and author login. |

The checker's README documents its external-config rule and masked output;
this file documents only the fixture conventions.
