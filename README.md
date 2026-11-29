# Omarchy laptop recovery investigation

Avanish Kasar · November 2026 · Lenovo IdeaPad S540 with Intel Comet Lake-U graphics and an NVIDIA MX250

This repository follows three failures and trade-offs encountered while recovering an encrypted hybrid-graphics laptop. It contains an i915 incident report, two Omarchy proposals, selected register evidence and two read-only Python tools. Only the audited public selection is included; complete diagnostic captures remain private.

- **Graphics.** Standalone DRM and off-screen Wayland workloads both produced Intel render-engine timeouts. The Wayland hang persisted after unloading NVIDIA. One short trial completed at a 300 MHz cap. The initiating fault and the clock during failure remain unknown. [i915 report and selected registers](submissions/i915/REPORT.md)
- **Encrypted boot.** An incompatible initramfs hook combination prevented root activation. A later image reached cryptsetup but encountered policy rejection. Offline reconstruction confirms drift from the historical enrolled PCR 7 state. The changed event and the credential used on intervening fast boots remain unknown. [PCR findings and audit CLI](docs/TPM_PCR_FINDINGS.md) · [Opt-in migration proposal](submissions/omarchy-tpm/PROPOSAL.md). Upstream implementation is in progress in [omacom/omarchy#20208](https://github.com/omacom/omarchy/pull/20208); this repository's evidence covers its untested TPM-refusal fallback case.
- **Boot image size.** The retained normal UKI measured 54,761,472 bytes and the LTS UKI 330,795,520 bytes. The historical timing comparison also changed menu timeout. A controlled benchmark is still needed to estimate the timing benefit. The topology-aware change is proposed upstream in [omacom/omarchy#16848](https://github.com/omacom/omarchy/pull/16848); its detection logic was dry-run on this laptop and selected `MODULES=(i915)` without `kms`. [UKI proposal](submissions/omarchy-uki/PROPOSAL.md) · [Measurement provenance](docs/PROVENANCE.md)

## Publication status

The public repository defaults to `main`. The TPM follow-up was posted in discussion #11391, and the existing comment on issue #15798 was linked. [Public repository](https://github.com/avanishkasar/omarchy-upstream-investigation) · [Posted follow-up](https://github.com/omacom/omarchy/discussions/11391#discussioncomment-20000929) · [Existing issue comment](https://github.com/omacom/omarchy/issues/15798#issuecomment-7251488670)

The i915 report is public here and awaits filing on the official tracker. All four GitHub CI jobs passed. [i915 report](submissions/i915/REPORT.md) · [GitHub Actions run](https://github.com/avanishkasar/omarchy-upstream-investigation/actions/runs/46269594087)

## Read the investigation

Start with the [case study](docs/CASE_STUDY.md) or follow the [experiment timeline](docs/EXPERIMENT_TIMELINE.md). The [contribution roadmap](CONTRIBUTION_ROADMAP.md) ranks the drafts and identifies the evidence each needs. The [upstream research](docs/UPSTREAM_RESEARCH.md), [source provenance](docs/PROVENANCE.md) and [handoff](docs/RESUME.md) record the November 29 baseline.

## Run the offline checks

From the repository root, with Python 3.13 or 3.14 and the standard library:

```powershell
python -B -m unittest discover -s tests -v
python tools/pcr_policy_audit.py --help
python submissions/omarchy-tpm/validate_tpm.py --help
```

The PCR audit compares a measured boot log with a simple policy digest. The migration validator checks proposed manifest, trial and rollback records under a different policy. Both operate on local files. Boot integration still requires an initrd activation observer, a systemd port of the modern snapshot and restore hooks, and disposable-VM boot and recovery tests. This package supplies no privileged installer. [Verifier contract and VM acceptance criteria](submissions/omarchy-tpm/PROPOSAL.md)
