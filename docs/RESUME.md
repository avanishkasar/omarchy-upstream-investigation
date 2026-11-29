# Investigation handoff · November 29, 2026

Resume from the personal branch `feat/tpm-validation`, which includes the documentation baseline from `research/omarchy-contributions` and tested offline components. The upstream Omarchy checkout stays unmodified on `research/tpm-proposal`. The [case study](CASE_STUDY.md) summarizes observed behavior. The [provenance record](PROVENANCE.md) distinguishes the installed packages, research checkouts and retained UKIs. The [roadmap](../CONTRIBUTION_ROADMAP.md) records submission order and project-specific review requirements.

## Reproduce the local checks

```powershell
python -B -m unittest discover -s tests -v
```

The suite uses synthetic fixtures and local files. It covers migration record validation and the independent PCR replay and policy comparison. The CI matrix targets Windows and Linux with Python 3.13 and 3.14. A successful test run establishes offline behavior only. [PCR audit usage](TPM_PCR_FINDINGS.md) · [Migration verifier usage](../submissions/omarchy-tpm/PROPOSAL.md)

## Outstanding evidence

- **TPM.** Historical policy drift is established. An enrollment-time event sequence is missing, so the first changed measurement remains unknown. A prospective experiment would need paired event logs at enrollment and before root activation, plus a positive credential-specific receipt. A disposable VM with separate password recovery is the proposed fixture. [PCR findings](TPM_PCR_FINDINGS.md)
- **GPU.** The public register selections are ready for review. Full captures remain private. A maintainer may be able to identify additional non-memory fields worth sharing. The i915 duplicate inventory, instantaneous failure clock and a matched workload comparison remain open. [Incident report](../submissions/i915/REPORT.md)
- **UKI.** Two measured files resolve the size question for the retained artifacts. A same-kernel build pair, fixed menu timeout, repeated boots and pre-unlock display-route checks are still needed for the proposed optimization. [UKI experiment](../submissions/omarchy-uki/PROPOSAL.md)
- **Package provenance resolved.** The release-3 recipe hash matches the distributed build record and pins `ac2690cd7be4f47e4a255f5e2e78d904d436b068`. All 555 distributed commands match the installed manifest and tagged blobs. Keep this installed baseline separate from the newer development checkout. [Package audit](PACKAGE_SOURCE_AUDIT.md)

No VM trial, new laptop boot or publication was part of the offline packaging work. The last collection recorded an active 300 MHz cap and an Intel-rendered desktop. Future live experiments and external submissions require a separate decision.
