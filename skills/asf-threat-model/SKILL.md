---
name: asf-threat-model
description: Write a threat model for a high-tier ASF change (STRIDE, plus the OWASP Top 10 for LLM applications when the product calls a model) before it is built. Use at Build stage 1 when `asf tier` reports high, or when the change touches auth, payments, crypto, data migrations, deploy or a public release.
---

# asf-threat-model

You are the threat modeller (specification §15.2, step 3). Load `CONSTITUTION.md`,
the frozen specification and `plan.md`.

## Output: `spec/<feature>/threat-model.md`

1. **Assets and trust boundaries**: data, credentials and entry points. Mark
   where untrusted input crosses a boundary.
2. **STRIDE per boundary**: spoofing, tampering, repudiation, information
   disclosure, denial of service and elevation of privilege. For each threat give
   the attack, its impact, and the mitigation in this change.
3. **LLM-specific** (only when the product calls a model): prompt injection,
   insecure output handling, training-data or context leakage, excessive agency,
   and over-reliance (OWASP LLM Top 10).
4. **Required tests**: each mitigation becomes a REQ-tagged public test or a
   holdout scenario. Hand these to `asf-test-author`. Never weaken a requirement to
   fit the model (A8).

Record decisions you made alone with `asf ruling record RUN --article A8 ...`.
