# Threat model: <project>: protect what, from whom

<!-- Written to docs/eos/threat-model.md. Check with: python3 scripts/validate/threat_lint.py --file docs/eos/threat-model.md
     Replace every triple-underscore field; the unfilled template fails with THREAT-STRIDE and THREAT-TABLE on purpose.
     Sibling of AUTH-template.md and SECURITY-template.md. Skill: eos-threat-model. -->

## Assets (protect)
- User data: ___
- Payments or financial data: ___
- Keys and credentials: ___
- Add rows as the project's actual data model requires.

## Adversaries (threats)
- Bots and automated abuse: ___
- Other authenticated users (lateral access, IDOR): ___
- Scrapers and unauthenticated external actors: ___
- Insider or compromised-credential scenario, if relevant: ___

## STRIDE pass
<!-- One line per category. A category that does not apply says "N/A" followed by the reason; empty is a failure. -->
- Spoofing: ___
- Tampering: ___
- Repudiation: ___
- Information disclosure: ___
- Denial of service: ___
- Elevation of privilege: ___

## Mitigations in place vs. open
<!-- Status is one of Done, Planned, Open, Mitigated, Accepted risk. A row marked Accepted risk needs a Reason
     and an owner named in it; every other row needs a mitigation. Revisit when the attack surface changes
     (new integration, new data type, new auth flow). -->
| Threat | Mitigation | Status | Reason |
|---|---|---|---|
| ___ | ___ | ___ | |
