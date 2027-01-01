# Sample bundles for testing the verifier

**Use release `meshlogic-console-v2.19.0` / `meshlogic-cloud-backend-v2.64.0` (20 December 2026) or later.** Every result below is for exit scheme `meshlogic.verify-exit.v2`, which `meshlogic-verify --version` prints and the JSON report carries as `exit_scheme`. The release before it, `meshlogic-console-v2.18.0` / `meshlogic-cloud-backend-v2.63.0`, also accepts `--test-key`, but it exits 2 for every sample except `01`, and reports `09` and `10` as NOT_YET_WITNESSED. Releases before that have no `--test-key`.

Use these to see `meshlogic-verify` pass and fail before you rely on it. They cover tests T1 to T4 in section 5 of the [auditor validation pack](../docs/auditor-validation-pack.md), plus one bundle for each remaining verdict.

**They are not evidence.** The records are made up, and the bundles are signed with a published test key. They hold no client data and no MeshLogic production data.

## Run them

```sh
meshlogic-verify --test-key 01-proven.zip
echo $?
```

The exit codes, in `meshlogic.verify-exit.v2`:

| Exit code | Means | Verdicts |
|---|---|---|
| 0 | Every record is PROVEN | PROVEN |
| 1 | A FINDING: something does not verify | ALTERED, UNTRUSTED_KEY, MALFORMED, WITNESS_INVALID |
| 2 | Not proven, and not a finding | NOT_YET_ANCHORED, NOT_YET_WITNESSED, UNVERIFIABLE |
| 64 | The arguments are wrong | |
| 74 | The report file asked for could not be written (the result is still printed) | |

The result is the worst verdict of any record, in this order: MALFORMED, UNTRUSTED_KEY, ALTERED, WITNESS_INVALID, UNVERIFIABLE, NOT_YET_ANCHORED, NOT_YET_WITNESSED, PROVEN.

## What the witness verdicts mean

The witness is the RFC 3161 timestamp and the transparency-log receipt that vouch for a sealed root. Three verdicts are about the witness, not the record:

- **NOT_YET_WITNESSED**: the bundle carries no witness for the record's period yet. Nothing is wrong; the witness is expected later, once the period's root is published to the log. If a fresh export of the same records still reads NOT_YET_WITNESSED much later, raise it with MeshLogic.
- **UNVERIFIABLE**: a witness is there, but the trust this run was given cannot judge it: it names a log, or a timestamp authority's certificate chain, that this verifier was not given trust for. It is not a finding against the record, and a fresh copy of the bundle will not change it: this is about the verifier's trust, not the bundle. Run the current verifier release. ★ If it is still UNVERIFIABLE, raise it with MeshLogic.
- **WITNESS_INVALID**: a FINDING. The witness is there and does not verify: it does not parse, its signature fails, it vouches for a different root, or its signing certificate breaks RFC 3161. It may be forged, or it may have been damaged in transit: get a fresh copy of the bundle and run it again either way. It does NOT say the record changed (that is ALTERED), and the record's own hash may be intact.

Every line printed with `--test-key` starts with `[TEST KEY]`. A report with that label is a test, never a result about real evidence.

| File | Pack test | What is wrong with it | Each record reads | Result | Exit code |
|---|---|---|---|---|---|
| `01-proven.zip` | T1 | Nothing | both PROVEN | PROVEN | 0 |
| `02-altered.zip` | none | One record changed, and the bundle signed again with the same key | first ALTERED, second PROVEN | ALTERED | 1 |
| `03-changed-after-signing.zip` | T2 | One byte of one record changed, and the bundle not signed again | both UNTRUSTED_KEY | UNTRUSTED_KEY | 1 |
| `04-different-key.zip` | T3 | Signed with a different key | both UNTRUSTED_KEY | UNTRUSTED_KEY | 1 |
| `05-not-yet-anchored.zip` | none | One record is not sealed yet | first NOT_YET_ANCHORED, second PROVEN | NOT_YET_ANCHORED | 2 |
| `06-not-yet-witnessed.zip` | none | Sealed and timestamped, but with no transparency-log witness yet | both NOT_YET_WITNESSED | NOT_YET_WITNESSED | 2 |
| `07-malformed-record.zip` | none | One record's proof cannot be read | first MALFORMED, second PROVEN | MALFORMED | 1 |
| `08-corrupted-file.zip` | T4 | The file is cut in half | none: the file cannot be read | MALFORMED | 1 |
| `09-witness-invalid.zip` | none | The transparency-log witness names the trusted log but is signed by another key | both WITNESS_INVALID | WITNESS_INVALID | 1 |
| `10-unverifiable.zip` | none | The transparency-log witness is from a log this verifier is not given trust for | both UNVERIFIABLE | UNVERIFIABLE | 2 |

`expected.json` holds the same table for scripts, with the SHA-256 of each file.

## Three more checks worth making

- **Run `01-proven.zip` without `--test-key`.** Both records must read UNTRUSTED_KEY, with exit code 1. The verifier does not accept the test key as the real one.
- **Run a genuine bundle with `--test-key`.** Every record must read UNTRUSTED_KEY, with exit code 1. Test mode does not accept the real key.
- **Change a copy of `01-proven.zip` yourself** and run it with `--test-key`. No record may be reported intact. This is the pack's test T5, made on a sample.

## Limits

- `09` and `10` each show one way to reach their verdict: a receipt signed by the wrong key, and a receipt from a log the verifier does not trust. The other ways (a receipt that does not parse, a timestamp that does not parse, a timestamp whose signature fails) are checked by the verifier's own build tests, and have no sample here.
- Where a period carries a re-stamp (a second timestamp) and the original token fails while the re-stamp verifies, the verdict rests on the re-stamp. Whether the failing original should also be reported is an open question.

## What is real in them, and what is not

| Part | In the samples |
|---|---|
| Records | Made up. Each one is a short text label |
| Bundle signature | Made with a test key |
| RFC 3161 timestamp | Real, from freeTSA, 6 July 2026 |
| Transparency-log witness | A test stand-in, not the public Rekor log. Using the real log would mean publishing an entry for made-up evidence |

So a pass here shows that the verifier's checks work. It does not show that a public log witnessed anything.

## The test keys are public on purpose

Each one is a P-256 key whose private scalar is the SHA-256 of a fixed text:

| Key | Text |
|---|---|
| Signs the bundles | `meshlogic.conformance.bundle-test-key.v1` |
| Signs as the witness | `meshlogic.conformance.witness-test-key.v1` |
| The different key in `04-different-key.zip` | `meshlogic.conformance.other-test-key.v1` |

Anyone can sign with them, so they prove nothing outside `--test-key`. You can use them to build your own altered and re-signed bundle, like `02-altered.zip`.
