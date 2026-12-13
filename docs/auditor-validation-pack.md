# meshlogic-verify: validation pack for audit firms

**Audience:** an engagement team, and the firm's methodology or technology-approval function, before the team relies on `meshlogic-verify` output.
**Applies to:** the releases published on this repository's Releases page. Where something below is not yet available, this pack says so.

---

## 1. Why this pack exists

Most firms require a tool to be approved before an engagement team relies on its output. Firm-level quality management standards, such as ISQM 1, make the firm responsible for the technological resources its engagements use. This pack puts what that approval needs in one place:

- what the tool does and does not establish (§2, §3);
- how to get the tool without trusting MeshLogic (§4);
- how to test the tool yourself before you rely on it (§5);
- what each verdict means, and what it does not mean (§6);
- what goes in the working papers (§7);
- what the firm still has to do (§8);
- where the method's independence currently stands (§9), and what is not yet available (§10).

The tool is designed so that **the firm does not need to trust MeshLogic** to rely on its result. You can re-perform every step below on your own machine, against sources MeshLogic does not control.

## 2. What the tool establishes

For each record in a proof bundle, `meshlogic-verify` runs these checks offline:

| Check | What it tells the auditor |
|---|---|
| Signature against the key pinned into the binary | The record was sealed by MeshLogic's production signing key and has not changed since it was sealed. |
| Merkle commitment | The record is part of the committed set the bundle claims; it was not added or substituted afterwards. |
| RFC 3161 timestamp | An independent timestamp authority attests that the commitment existed no later than the stated time. |
| Sigstore Rekor witness | The commitment was recorded in a public transparency log that neither MeshLogic nor the client controls. |

In auditing terms, this is evidence about **integrity** (not modified after sealing) and **origin** (sealed by this producer, at or before this time). It bears on the questions the audit-evidence standards ask about information produced by the entity and about electronic information: whether it is reliable, and whether it has been altered. Examples are PCAOB AS 1105 and AICPA SAS 142. Which requirement it supports, and how far, is the firm's judgement.

## 3. What the tool does NOT establish

State these limits in the working papers. They are the limits of the method, and the firm should not play them down.

- **Completeness.** A PROVEN record shows that this record is intact. It does not show that every event that should have been recorded was recorded. An event that was never captured cannot be in a bundle.
- **Accuracy at capture.** Sealing happens at capture. If the information was wrong when it was captured, the tool preserves it faithfully, and it is still wrong.
- **Control effectiveness.** The tool tests evidence, not controls. Whether a control operated effectively remains the auditor's judgement, based on the auditor's own procedures.
- **Records outside the bundle.** The verifier prints the bundle's scope (the `SCOPE:` line). A `committed-only` bundle deliberately leaves out records that are not yet anchored.

The verifier is **tamper-evident**, not tamper-proof: it detects alteration, it does not prevent it. It does not replace sampling or other procedures. It changes how much of the integrity question those procedures have to carry.

## 4. Obtaining the tool without trusting MeshLogic

Source: this repository's **Releases** page. Binaries are published for Linux x86-64, macOS (Apple silicon) and Windows x86-64. The [README](../README.md) gives the exact commands.

Do all four steps. Each one closes a different gap.

1. **Checksum** the binary against its `.sha256` asset. This shows the download was not corrupted in transit. It does not show authenticity, because the checksum comes from the same place as the binary.
2. **Ask the binary which key it trusts:** run `meshlogic-verify-<platform> --print-pinned-spki`. The output must equal the release's `meshlogic-verify.spki.b64` asset.
3. **Anchor that key outside MeshLogic.** Run `cosign verify-blob` against the release's `meshlogic-verify.spki.bundle.json`, using the exact command in the README.
   - `Verified OK` means that Sigstore's Fulcio certificate authority issued the signing certificate to MeshLogic's release workflow on GitHub Actions, and that the signing is recorded in the public Rekor log. Fulcio issues certificates against GitHub's OIDC identity. Neither the firm nor MeshLogic controls these services.
   - The identity pattern in that command accepts two repository names, `MeshLogic-Platform-Prod` and `meshlogic-platform`. The build repository was renamed, and each release's certificate records the name it had at signing time. Both names are in the same GitHub organisation, `MeshLogic-Pty-Ltd`.
4. **Record** in the working papers: the release tag, the SHA-256 of the binary you used, the pinned key, the cosign output and the date.

Known gap: the Windows binary is not yet Authenticode-signed, so a locked-down Windows audit laptop may refuse to run it. Until a signed build is published, use the Linux or macOS build, or a sandbox your firm has approved.

## 5. Testing the tool before relying on it

A firm should see the tool fail before it trusts a pass. A tool that has only ever said PROVEN has not been tested.

| Test | Bundle | Expected verdict | Expected exit code |
|---|---|---|---|
| T1 Positive control | a genuine sample bundle | every record PROVEN | 0 |
| T2 One byte changed in one record | tampered sample A | that record ALTERED, the others PROVEN | 2 |
| T3 Record re-signed with a different key | tampered sample B | UNTRUSTED_KEY | 2 |
| T4 Corrupted bundle file | tampered sample C | MALFORMED | 2 |
| T5 The firm's own tamper | the genuine sample, edited by the firm | the edited record is not PROVEN | 2 |

T5 matters most. On a copy of the genuine sample, the firm makes a change of its own choosing and confirms that the tool catches it. Pre-built tampered samples only show that the tool catches the tampering MeshLogic chose.

**Availability:** the sample bundles for T1 to T4 are **not yet published**. When they are, they will be built from synthetic data in MeshLogic's own demo tenant and will contain no client information. Until then, T5 can be run on any genuine bundle the firm has received, with the client's agreement. Record in the approval file that T1 to T4 were not run, rather than leaving out this section.

## 6. Verdicts

| Verdict | Meaning | What the auditor does |
|---|---|---|
| PROVEN | The signature, commitment, timestamp and transparency-log witness all check out against the pinned roots. | Rely on integrity and origin for this record, within the limits in §3. |
| ALTERED | The record's content does not match what was sealed. | Treat it as a finding. Do not rely on the record; ask the client how it changed. |
| UNTRUSTED_KEY | The record was signed by a key other than the pinned production key. | Treat it as a finding: the record did not come from the sealed production path. |
| NOT_YET_ANCHORED | The record is sealed, but its commitment has not yet been anchored. | Not a failure. Verify again after the anchoring interval, or request a `committed-only` bundle. |
| NOT_YET_WITNESSED | The commitment is anchored, but the transparency-log witness is not yet present. | Not a failure. Verify again later. |
| MALFORMED | The bundle or record cannot be parsed. | Request a new export. If it happens again, treat it as a finding. |

Exit code 0 means every record is PROVEN. Exit code 2 means at least one record is not, or the bundle is unreadable. Exit code 64 is a usage error.

## 7. Working papers

Record, for each engagement:

- the release tag and the SHA-256 of the binary used (§4, step 4);
- the cosign output (§4, step 3);
- the results of T1 to T5 (§5), at least once for each release the firm approves;
- for each bundle relied on: the bundle file's SHA-256, the `SCOPE:` line, the full verifier report and the exit code;
- the limits in §3, stated as limits.

A printable report designed to be filed as-is is not yet available. Until it is, file the verifier's text output.

## 8. What the firm still does

- Tests **completeness** with its own procedures. Any completeness evidence MeshLogic offers is MeshLogic's evidence about MeshLogic's own capture. The firm decides what weight it carries.
- Tests the **controls** themselves.
- Decides whether to rely on the result at all. This pack informs that decision; it does not make it.

## 9. Independence of the method

A fair objection: MeshLogic built the verifier that checks MeshLogic's evidence. The design answers part of that objection:

- the trust roots are constants pinned into the binary, and there is no option to substitute others;
- the signing key is anchored in public Sigstore infrastructure (§4, step 3);
- the timestamp and the transparency-log witness come from third parties.

**The verifier's code has not yet been reviewed by an independent party.** A firm should take that into account, and may ask MeshLogic about the status of such a review. MeshLogic does not claim independent assurance that it does not have.

## 10. Not yet available

| Item | State |
|---|---|
| Sample bundles for §5, T1 to T4 | not yet published |
| Authenticode-signed Windows build | not yet published |
| Printable verification report for working papers | not yet available |
| Independent review of the verifier's code | not yet done |
| Bit-for-bit reproduction of a release build by someone outside MeshLogic's release pipeline | not yet done. The build is pinned (`cargo build --locked --release`), but nobody has yet re-performed it independently and compared the output. |

## Reporting a problem

If the tool gives a result that looks wrong, or you find a weakness in the method, report it through [SECURITY.md](../SECURITY.md). Please do not open a public issue for a suspected vulnerability.
