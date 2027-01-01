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
- where the method's independence currently stands (§9), and what is not yet available (§10);
- where the tool sits against the standards a firm is likely to apply (§11);
- a template for documenting the use of a tool the firm has not approved (§12).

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

The expected exit code depends on the release's **exit scheme**. Run `meshlogic-verify --version` first.

- A release that prints `exit-scheme meshlogic.verify-exit.v2` uses the **v2** column. The first is `meshlogic-cloud-backend-v2.64.0` / `meshlogic-console-v2.19.0` (20 December 2026).
- An earlier release does not accept `--version`: it reports a usage error, exit 64. Use the **before v2** column for it.

Record the release and its exit scheme in the working papers.

| Test | Bundle | Expected verdict | Expected exit code, v2 | Expected exit code, before v2 |
|---|---|---|---|---|
| T1 Positive control | `01-proven.zip` | every record PROVEN | 0 | 0 |
| T2 One byte changed in one record, file not re-signed | `03-changed-after-signing.zip` | every record UNTRUSTED_KEY. The summary says the events were not checked because the bundle's signature does not verify ("the file may have been changed after it was signed") | 1 | 2 |
| T3 Bundle signed with a different key | `04-different-key.zip` | every record UNTRUSTED_KEY | 1 | 2 |
| T4 Corrupted bundle file | `08-corrupted-file.zip` | MALFORMED | 1 | 2 |
| T5 The firm's own tamper | a copy of `01-proven.zip`, or of a genuine bundle, with a record's content changed by the firm | no record reported intact: every record UNTRUSTED_KEY, or MALFORMED if the edit breaks the file | 1 | 2 |

T5 matters most. On a copy of `01-proven.zip`, or of a genuine bundle it has received with the client's agreement, the firm makes a change of its own choosing and confirms that the tool catches it. Pre-built tampered samples only show that the tool catches the tampering MeshLogic chose.

**What counts as a T5 change.** The signature covers the bundle's *content*: the file is parsed, put into one canonical form (RFC 8785), and that form is what was signed. So T5 must change content: a record's timestamp, hash or event field, the scope, or a commitment. Some edits change the file but no signed content, and the tool correctly still reports them PROVEN:

- formatting: whitespace, line breaks, or the order of keys;
- a field added that the verifier does not read (it is dropped when the file is parsed);
- the convenience labels `signature.key_id` and `signer_fingerprint_sha256`. Trust comes only from the key the verifier pins, never from these labels.

A re-stamp token (`restamp_tst_der_b64`) also sits outside the signature, so a timestamp can be re-stamped after signing. A re-stamp cannot make a false time PROVEN. It counts only if it verifies over the period root, which is signed, against a timestamp authority this verifier trusts. A re-stamp that is wrong for the period root lowers the period to NOT_YET_WITNESSED, even beside a good original. A good re-stamp beside an original that verifies leaves the period as it was, with the original's time. Where the original does not verify against this verifier's roots, a good re-stamp can carry the period: the report then says the root existed no later than the RE-STAMP time and that the second timestamp was used. So adding a good re-stamp in T5 can make a period's timestamp check pass where it failed before, at the later time. That is expected behaviour, not a missed change. Record in the working papers exactly what was changed, so a reviewer can see that T5 changed content.

**Why T2 fails the whole bundle.** The bundle's signature covers every record. A change made by anyone who does not hold MeshLogic's signing key breaks that signature, and the tool checks it first. So the tool reports that no record could be checked, rather than naming the changed record. It does not report the bundle as intact. To find which record changed, ask for a fresh copy from the source and compare the two files.

Each record also carries its own seal: an inclusion proof to its period's root. Once that root is anchored and witnessed, an independent timestamp authority has stamped it and a public transparency log has witnessed it; until then the record reads NOT_YET_ANCHORED or NOT_YET_WITNESSED (§6). If the holder of the signing key changed a record and re-signed the bundle, the signature would pass, but that record would read ALTERED, and the other records would keep their own verdicts. `02-altered.zip` shows that case, signed again with the published test key. On a genuine bundle it cannot be built without MeshLogic's production key.

**Where the samples are, and how to run them.** The bundles named above are in this repository's [`samples`](../samples) folder, with one more for each remaining verdict in §6. Run each with `--test-key`, and use release `meshlogic-console-v2.19.0` / `meshlogic-cloud-backend-v2.64.0` or later:

```sh
meshlogic-verify-<platform> --test-key 01-proven.zip
echo $?
```

- The samples are built from synthetic data and signed with a published test key, never the production key. They contain no client information.
- Every line of output starts with `[TEST KEY]`, so a sample cannot be mistaken for real evidence. Without `--test-key`, the verifier does not accept any sample.
- The timestamp in them is real. The transparency-log witness is a test stand-in, not the public Rekor log. So these tests show that the tool's checks work, not that a public log witnessed anything.
- `--test-key` first shipped in `meshlogic-console-v2.18.0` / `meshlogic-cloud-backend-v2.63.0`. With an earlier release, T1 to T4 cannot be run: record that in the approval file, rather than leaving out this section.

## 6. Verdicts

| Verdict | Meaning | What the auditor does |
|---|---|---|
| PROVEN | The signature, commitment, timestamp and transparency-log witness all check out against the pinned roots. | Rely on integrity and origin for this record, within the limits in §3. |
| ALTERED | The record's content does not match what was sealed. | Treat it as a finding. Do not rely on the record; ask the client how it changed. |
| UNTRUSTED_KEY | The bundle's signature is missing, does not verify against the pinned production key, or was made with another key. Most often the file was changed after it was signed. It applies to every record in the bundle, because none could be checked. | Treat it as a finding. Do not rely on any record in the file. Ask for a fresh copy from the source. If the fresh copy verifies, compare the two to find what changed. |
| NOT_YET_ANCHORED | The record is sealed, but its commitment has not yet been anchored. | Not a failure. Verify again after the anchoring interval, or request a `committed-only` bundle. |
| NOT_YET_WITNESSED | The commitment is anchored, but the transparency-log witness is not yet present. | Not a failure. Verify again later. |
| MALFORMED | The bundle or record cannot be parsed. | Request a new export. If it happens again, treat it as a finding. |
| WITNESS_INVALID (v2) | A timestamp or transparency-log witness is in the bundle but does not verify. It does not parse, its signature fails, it vouches for a different root, or its signing certificate breaks RFC 3161. It does not say the record changed. | Treat it as a finding about the witness. Request a fresh export and verify again, because damage in transit grades the same way. |
| UNVERIFIABLE (v2) | A witness is there, but this verifier was not given the trust to judge it (a log or timestamp authority it does not trust). Not a finding against the record. A fresh copy of the bundle will not change it. | Verify with the current release. If it still reads UNVERIFIABLE, raise it with MeshLogic. |

A release before v2 has no WITNESS_INVALID or UNVERIFIABLE: it grades those cases NOT_YET_WITNESSED.

**Exit codes, v2** (`meshlogic.verify-exit.v2`, printed by `--version` and carried as `exit_scheme` in the JSON report):

| Exit code | Means | Verdicts |
|---|---|---|
| 0 | Every record is PROVEN | PROVEN |
| 1 | A finding: something does not verify, or the bundle is unreadable | ALTERED, UNTRUSTED_KEY, MALFORMED, WITNESS_INVALID |
| 2 | Not proven, and not a finding | NOT_YET_ANCHORED, NOT_YET_WITNESSED, UNVERIFIABLE |
| 64 | Usage error | |
| 74 | The report file asked for could not be written (the result is still printed) | |

**Exit codes, before v2:** 0 means every record is PROVEN. 2 means at least one record is not, including a finding, or the bundle is unreadable. 64 is a usage error. 74 means the report file could not be written.

★ A script that treats any non-zero exit as "not proven" works with both schemes. A script that tests for exit 2 specifically misses a v2 finding, which exits 1. Check the scheme before branching on a particular code.

## 7. Working papers

Record, for each engagement:

- the release tag and the SHA-256 of the binary used (§4, step 4);
- the cosign output (§4, step 3);
- the results of T1 to T5 (§5), at least once for each release the firm approves;
- for each bundle relied on: the bundle file's SHA-256, the `SCOPE:` line, the full verifier report, and the exit code with its exit scheme (§6);
- the limits in §3, stated as limits.

From release `meshlogic-console-v2.18.0` (18 December 2026), the verifier writes a report designed to be filed as-is:

    meshlogic_verify <bundle.zip> --report <new-file.html>

This writes one self-contained HTML page (print it to PDF from a browser) and a JSON file with the same content beside it. It never overwrites an existing file. If the report cannot be written, the result is still printed and the exit code is 74. The same bundle checked with the same verifier file gives the same bytes, so a reviewer can run the check again and compare. The page leaves a line for the date the firm ran it. With an earlier release, file the verifier's text output.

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
| Authenticode-signed Windows build | not yet published |
| Independent review of the verifier's code | not yet done |
| Bit-for-bit reproduction of a release build by someone outside MeshLogic's release pipeline | not yet done. The build is pinned (`cargo build --locked --release`), but nobody has yet re-performed it independently and compared the output. |

## 11. Standards map

This section points to the paragraphs a firm is likely to look at when deciding whether, and how, to use the tool. It paraphrases them. It is not professional advice. The firm reads the standards itself and makes its own judgement. Each paragraph number below was checked against the published text named in the "Source" column.

### 11.1 Where the tool's output is relevant

| Standard | Paragraphs | What they ask, in brief | Where the tool is relevant | What the tool leaves to the firm |
|---|---|---|---|---|
| IAASB proposed ISA 500 (Revised), *Audit Evidence*: exposure draft ED-500 (2026) | 11, 12, 13; A4; A46 to A50 | The auditor evaluates the relevance and reliability of information intended to be used as audit evidence, considering its source and the reliability attributes that matter for the procedure (11). For information produced by the entity, accuracy and completeness are evaluated as needed (12). A4 lists the attributes: accuracy, completeness, authenticity, absence of bias, credibility. Authenticity covers both an authorised source and absence of inadequate alteration. A49 lists understanding the authenticity features of digital documents, such as digital signatures, as one procedure where authenticity matters. A50: not every record needs an authenticity check. | **Authenticity**, on both limbs: the record was sealed by the named producer, and has not changed since it was sealed (§2). | Accuracy, completeness, absence of bias and credibility (§3, §8). Whether authenticity is significant for the procedure at all. |
| PCAOB AS 1105, *Audit Evidence*, paragraph .10A (adopted in PCAOB Release 2024-007; effective for fiscal years beginning on or after 15 December 2025) | .10A and note 3B | For external information the company received electronically and then gives to the auditor, the auditor understands the source and how the company received, kept and processed it, including any modification. The auditor then either tests the information for modification by the company or tests the controls over that, including IT general and automated controls. PCAOB Release 2025-004 (18 September 2025) is a policy statement on implementing .10A(b). | **Modification after sealing.** A record that verifies PROVEN has not changed since it was sealed. | What happened to the information before sealing, and the company's process for receiving it. The firm decides whether verification is a test for modification under .10A(b) in its circumstances. |
| AICPA SAS No. 142, *Audit Evidence* (AU-C section 500; effective for audits of financial statements for periods ending on or after 15 December 2022) | 7, 8, 10; A27 to A30; A45 to A47 | The auditor evaluates information to be used as audit evidence for its relevance and reliability, including its source (7a), and obtains evidence about its accuracy and completeness as necessary (8b). A27 names four attributes that affect reliability: accuracy, completeness, authenticity and susceptibility to management bias. It says they also apply when automated tools and techniques are used. A28 and A29: where information was transformed into electronic form, or exists only in electronic form, its reliability may depend on controls over its transformation and maintenance, and undetected alteration is a greater risk. A30: an audit rarely involves authenticating documents, but where the auditor suspects a document is not authentic or was modified, further procedures may be needed. Paragraph 10: doubts about reliability call for modified or additional procedures. A45 to A47: the auditor may use automated tools and techniques to obtain audit evidence. | **Authenticity** in A27's sense, and the alteration risk A29 names: a record that verifies PROVEN was sealed by the named producer and has not changed since. Where a record is in doubt (A30, paragraph 10), verification is one procedure the auditor can choose. | Accuracy, completeness and management bias (§3, §8). The controls over the record before it was sealed (A28, A29). Whether the result is sufficient appropriate evidence. |
| IAASB ISQM 1, *Quality Management for Firms* | 32(f); A100, A101, A104 | The firm's quality objective covers appropriate technological resources (32(f)). A100 lists what a firm considers about an IT application, for example whether it operates as designed, whether its outputs suit their purpose, and the skills needed to use it. A101: a firm may prohibit applications until approved, or set policies for engagement teams using an application the firm has not approved. | This pack is written to supply the A100 matters for the firm's approval process (§4, §5, §9, §10). | The approval decision, and the firm's own policies. |
| IAASB ISA 220 (Revised), *Quality Management for an Audit of Financial Statements* | 25 to 28; A66, A67 | The engagement partner is responsible for the resources the engagement uses being used appropriately (28). Where an IT application is not firm-approved, firm policy may require competence to use it, testing of how it operates and how secure it is, and particular documentation on the audit file (A66). A67 lists factors for the partner's judgement: compliance with firm policy, the application operates as intended, and personnel are competent. | §12 is a template for that documentation. | The engagement partner's judgement. |
| APRA CPS 234, *Information Security* (in force from 1 July 2019) | 27 to 34 | A regulated entity tests the effectiveness of its information security controls through a systematic testing program, matched to threat, criticality and exposure (27). It assesses third parties' testing where it relies on it (28), escalates deficiencies it cannot fix in time (29), and uses skilled, functionally independent testers (30). It reviews the program's sufficiency at least annually (31). Internal audit reviews the design and operating effectiveness of the controls, including third parties' (32 to 34). | Internal audit or a tester can verify, independently and offline, that evidence the entity supplies about a control has not changed since it was sealed. | Whether the controls are effective. The tool tests evidence, not controls (§3). |

### 11.2 Not yet mapped

| Item | State |
|---|---|
| AICPA guide *SOC 2 Reporting on an Examination of Controls at a Service Organization Relevant to Security, Availability, Processing Integrity, Confidentiality, or Privacy* | **Not mapped.** The guide is not freely available, and MeshLogic has not checked the relevant paragraphs against the current edition. This pack will not cite paragraph numbers it has not read. |
| ISA 500 (Revised) as a final standard | ED-500 (2026) is an exposure draft, with comments due 15 December 2026. Paragraph numbers and wording may change before it is final, and it has no effective date yet. The current ISA 500 applies until then. This table will be re-checked when the final standard is published. |

### 11.3 Sources

| Standard | Source |
|---|---|
| ED-500 (2026) | IAASB, *Proposed International Standard on Auditing 500 (Revised), Audit Evidence*, exposure draft, August 2026 |
| AS 1105 .10A | PCAOB Release No. 2024-007 (12 June 2024) and PCAOB Release No. 2025-004 (18 September 2025) |
| SAS 142 | AICPA Auditing Standards Board, *Statement on Auditing Standards No. 142, Audit Evidence*, July 2020 |
| ISQM 1 | IAASB, *International Standard on Quality Management 1*, effective 15 December 2022 |
| ISA 220 (Revised) | IAASB, *ISA 220 (Revised)*, effective for periods beginning on or after 15 December 2022 |
| CPS 234 | APRA, *Prudential Standard CPS 234 Information Security*, July 2019 |

## 12. Template: documenting use of a tool the firm has not approved

Under ISA 220 (Revised) A66, firm policy may call for particular documentation on the audit file before a team uses an IT application the firm has not approved. This template collects what an engagement team is likely to need. Adapt it to the firm's own policy, which takes precedence over it.

```text
ENGAGEMENT
  Client / period:
  Engagement partner:
  Firm policy applied (name, version):
  Firm approval status of meshlogic-verify:  [ ] approved  [ ] not approved  [ ] approval pending

TOOL (pack §4, §7)
  Release tag:
  SHA-256 of the binary used:
  Obtained from (URL):
  Signature check (cosign) output filed at:

INTENDED USE
  Audit procedure(s) the output will support:
  Reliability attribute(s) the output addresses:   authenticity (origin; no alteration after sealing)
  Attributes NOT addressed by the tool, and the
  procedures performed for them instead (pack §3, §8):
    accuracy:
    completeness:
    other:

OPERATES AS INTENDED (pack §5; ISQM 1 A100; ISA 220 A66-A67)
  T1 positive control       result / exit code:          [ ] not run, reason:
  T2 one byte changed       result / exit code:          [ ] not run, reason:
  T3 different key          result / exit code:          [ ] not run, reason:
  T4 corrupted bundle       result / exit code:          [ ] not run, reason:
  T5 firm's own tamper      what was changed:  result / exit code:
  Performed by / date:

SECURITY OF USE
  Machine it ran on:
  Run offline:  [ ] yes  [ ] no
  Where bundles and outputs are stored:

COMPETENCE
  Team members who ran it, and how they were briefed:

KNOWN LIMITS CONSIDERED (pack §3, §9, §10)
  Items in §10 not yet available that affect this use:
  Independent review of the tool's code:  not yet done (pack §9)

RESULTS RELIED ON (pack §7)
  For each bundle: bundle SHA-256 | SCOPE line | verdict summary | exit code | report filed at

CONCLUSION
  Engagement partner's judgement that use is appropriate, and its basis:
  Signed / date:
```

## Reporting a problem

If the tool gives a result that looks wrong, or you find a weakness in the method, report it through [SECURITY.md](../SECURITY.md). Please do not open a public issue for a suspected vulnerability.
