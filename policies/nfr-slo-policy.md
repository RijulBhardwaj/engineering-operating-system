# NFR and SLO policy

Policy ID prefix: `NFR`. Status: proposal. Version 1.

## Scope

Applies to the NFR table in the PRD and to `docs/eos/slo.md` for any service with users. At `weekend` size the SLO may shrink to a one-line target; the NFR table is still required.

## Rules

- **NFR-R1** The PRD has an NFR table. Each row has an ID `NFR-<n>`, an ISO/IEC 25010 characteristic, a numeric target with unit (and a percentile where latency), a measurement method, and the verification test or alert that owns it.
- **NFR-R2** The table covers performance, reliability or availability, security, maintainability and, where there is a UI, accessibility or usability. A category is either addressed or marked N/A with a reason.
- **NFR-R3** No NFR contains an unquantified adjective. Latency targets use percentiles, not averages.
- **NFR-R4** Every NFR is referenced from the test plan, so each target reaches a test.
- **NFR-R5** An SLO document has at most five SLIs, each in good-over-total ratio form, a target below 100 percent, a stated window, and a written rationale for each number (data-based or a stated guess).
- **NFR-R6** The SLO document carries an error budget policy with actions, an owner, authors, reviewers and approvers, and says how dependency-caused misses are handled.
- **NFR-R7** An SLI states the user-visible outcome separately from how it is measured.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| NFR-R1, R2, R3, R5, R6 | NFR and SLO lint | `scripts/validate/nfr_lint.py` | planned (G-024) |
| NFR-R4 | Trace extended to NFR IDs | `scripts/validate/trace.py` | planned (G-021) |
| NFR-R1, R5, R6, R7 | SLO template and PRD template | `templates/observability/slo-template.md` | planned (G-056) |
| NFR-R1 | PRD NFR table | `templates/PRD/prd-template.md` | existing, edit planned (G-044) |
| NFR-R1..R6 | Standard profile design gate | `scripts/gate/design-gate.sh` | planned (G-037) |

The `lite` profile skips the NFR lint (INTERFACES section 8 profiles); `standard` and `strict` run it.

## Rationale

Agents default to functional-only specs, and without numbers later stages cannot verify performance or reliability (R-A stage D). The 25010 checklist, SLI ratio form, five-SLI limit and error budget policy contents come from the SLO workbook and book summaries in R-A stage D (S5, S6, S9). The two Google sources disagree on anchoring targets to current performance, so this policy requires only that the rationale is written down (R-A stage D). Percentiles over averages and a tighter internal margin come from S6. Skipping the lint under `lite` is a cost trade-off recorded in the gap register.

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`) with rule ID, owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` fails expired records.
