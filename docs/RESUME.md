# Investigation handoff · November 29, 2026

Resume from `main`, the default branch of the public investigation repository. The repository preserves `feat/tpm-validation` and `research/omarchy-contributions`. The upstream Omarchy checkout stays unmodified on `research/tpm-proposal`. [Public repository](https://github.com/avanishkasar/omarchy-upstream-investigation) · [Case study](CASE_STUDY.md) · [Provenance](PROVENANCE.md) · [Contribution roadmap](../CONTRIBUTION_ROADMAP.md)

The TPM follow-up was posted in discussion #11391, and the existing comment on issue #15798 was linked. The i915 report is public in the repository. The Anubis challenge and lack of authenticated GitLab access leave official filing and duplicate search pending. [Posted TPM follow-up](https://github.com/omacom/omarchy/discussions/11391#discussioncomment-20000929) · [Existing issue comment](https://github.com/omacom/omarchy/issues/15798#issuecomment-7251488670) · [i915 report](../submissions/i915/REPORT.md) · [Official i915 tracker](https://gitlab.freedesktop.org/drm/i915/kernel/-/issues)

## Reproduce the local checks

```powershell
python -B -m unittest discover -s tests -v
```

The suite uses synthetic fixtures and local files. It covers migration record validation and the independent PCR replay and policy comparison. All four CI jobs passed on Ubuntu and Windows with Python 3.13 and 3.14. These tests establish offline behavior. [GitHub Actions run](https://github.com/avanishkasar/omarchy-upstream-investigation/actions/runs/46269594087) · [PCR audit usage](TPM_PCR_FINDINGS.md) · [Migration verifier usage](../submissions/omarchy-tpm/PROPOSAL.md)

## Outstanding evidence

- **TPM.** Historical policy drift is established. An enrollment-time event sequence is missing, so the first changed measurement remains unknown. A prospective experiment would need paired event logs at enrollment and before root activation, plus a positive credential-specific receipt. A disposable VM with separate password recovery is the proposed fixture. [PCR findings](TPM_PCR_FINDINGS.md)
- **GPU.** The public register selections are ready for review. Full captures remain private. A maintainer may be able to identify additional non-memory fields worth sharing. The i915 duplicate inventory, instantaneous failure clock and a matched workload comparison remain open. [Incident report](../submissions/i915/REPORT.md)
- **UKI.** Two measured files resolve the size question for the retained artifacts. A same-kernel build pair, fixed menu timeout, repeated boots and pre-unlock display-route checks are still needed for the proposed optimization. [UKI experiment](../submissions/omarchy-uki/PROPOSAL.md)
- **Package provenance resolved.** The release-3 recipe hash matches the distributed build record and pins `ac2690cd7be4f47e4a255f5e2e78d904d436b068`. All 555 distributed commands match the installed manifest and tagged blobs. Keep this installed baseline separate from the newer development checkout. [Package audit](PACKAGE_SOURCE_AUDIT.md)

VM boot trials remain pending. The last laptop collection recorded an active 300 MHz cap and an Intel-rendered desktop. The publication work made no laptop changes. Future live experiments and external submissions require a separate decision.
