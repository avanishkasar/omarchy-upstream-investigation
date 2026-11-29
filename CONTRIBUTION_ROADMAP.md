# Contribution roadmap

## 1. Bring the encrypted-boot findings to the existing discussion

The most useful addition to the opt-in TPM request is the distinction between an image that cannot start root activation and a working cryptsetup unit that rejects a measured policy. The offline audit demonstrates the second failure from retained evidence. The migration validator gives reviewers a way to exercise rejection cases without touching a volume. The decision for maintainers is whether to pursue a disposable-VM prototype with an independent passphrase boot. [Existing issue](https://github.com/omacom/omarchy/issues/15798) · [Discussion](https://github.com/omacom/omarchy/discussions/11391) · [Proposal](submissions/omarchy-tpm/PROPOSAL.md)

Integration requires separate Limine and systemd-boot trials, staged UKIs, a working initrd snapshot/restore port and credential-specific proof of root activation. Exercise update, restore, failed unseal and password recovery before proposing a privileged installation path. [VM acceptance cases](submissions/omarchy-tpm/PROPOSAL.md)

## 2. Prepare the i915 report for maintainer review

Lead with the standalone DRM timeout and the off-screen Wayland reset failure after NVIDIA unload. Submit the distinct register selections and describe the two Wayland snapshots as one incident. Intel requests full error states and kernel logs. Only allowlisted fields are in the public package, so the available attachments limit command-stream diagnosis. The tracker blocked the November 29 duplicate search. A fresh duplicate check and a decision about acceptable diagnostic material are still pending. A current-mainline uncapped reproduction would be a separate experiment. [Draft and attachments](submissions/i915/REPORT.md) · [Intel filing guide](https://drm.pages.freedesktop.org/intel-docs/how-to-file-i915-bugs.html)

## 3. Measure the UKI change on a fixture

Compare two builds of the same kernel and package set at a fixed loader timeout. Verify early display, keyboard, unlock and recovery on each supported connector route. Record per-boot times and image sizes. The existing normal and LTS images give a useful size reference, while the historical timing pair motivates controlling the menu timeout. Treat a distribution change as a later decision. [Benchmark design](submissions/omarchy-uki/PROPOSAL.md)

## Submission status

The investigation is published and the approved TPM follow-up is posted. The i915 report is public in the repository, with official filing and duplicate search pending tracker access. The UKI benchmark remains a proposal. [Public repository](https://github.com/avanishkasar/omarchy-upstream-investigation) · [Posted TPM follow-up](https://github.com/omacom/omarchy/discussions/11391#discussioncomment-20000929) · [i915 report](submissions/i915/REPORT.md)

Omarchy's guidance calls for reviewing the exact post with the operator and using the actual model and harness in an agent-authored filing footer. Hyprwm requires human-written developer communications. The observations here have yet to isolate an Aquamarine-specific defect. [Omarchy contribution guide](https://github.com/omacom/omarchy/blob/f14b5f71/default/agents/skills/omarchy-contribute/SKILL.md) · [Hyprwm policy](https://github.com/hyprwm/.github/blob/main/policies/AI_USAGE.md)
