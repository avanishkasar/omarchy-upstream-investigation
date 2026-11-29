# Omarchy upstream contribution journal

## 2026-11-29 — Intake

- Authorized scope: collect evidence over SSH; research, develop and test offline; prepare submissions. No publishing, pushing, issues or PRs without final approval.
- Preserve boot entries, Windows, encryption, SSH and graphics. No reboot, uncapped rendering or frequency changes.
- SSH verified with public-key authentication. Running kernel: `7.2.15-4-omarchy`.
- Imported the supplied sanitized archive into the private quarantine directory pending independent sanitization review. SHA-256: `a3a6df9e2b7c7995128e79f6e414144d34eeaa14dc5634cc726de5dd8883e335`.
- Read packaged journal and executive summary before new investigation. Copied full remote journal.
- Existing journal distinguishes initial initramfs hook incompatibility, PCR7 mismatch after migration, subsequent successful unlocks, and a later unresolved policy rejection. Do not conflate these incidents.
- All full GPU dumps and session-derived evidence remain private; encoded GPU buffers are not public attachments.
- Initial source path assumption `~/.local/share/omarchy` was wrong; locate installed source through package ownership next.

## 2026-11-29 — Read-only acquisition and policy diagnosis

- Collected full historical repair scripts and three GPU error states, corresponding full dmesg captures where retained, current package/PCI inventory, kernel log and cryptsetup history. Stored only under ignored `evidence/private/`.
- Private folder inheritance disabled; access granted to the local owner, SYSTEM and Administrators. Confirm public export separately before staging.
- Installed `omarchy` and `omarchy-settings`: `4.5.0-3`, package build November 5. Installed `/usr/share/omarchy` has no Git metadata; its `version` file says `4.0.0.alpha`, so that file is not valid installed-version proof. Exact package-to-source mapping remains under investigation.
- Official development checkout: `f14b5f71a08f5bd181ab70163e685e7a270dc269`; Aquamarine: `557ea835bc75aa2ef66a4be810e2ed1f435c21f1`. Development checkout is not the installed source revision.
- Collected binary firmware TPM event log and systemd userspace measurement log. Read-only `systemd-pcrlock log` reports PCR7 replay matches the live register. Independent offline SHA-256 replay agrees.
- Reconstructed the simple SHA-256 PCR7 PolicyPCR digest: historical journal value matches the installed token policy hash; current value does not. No prefix of today's PCR7 sequence matches. The historical enrollment event log is missing, so the changed measurement cannot yet be identified. No re-enrollment performed.
- Boot reports Secure Boot disabled, systemd-stub 262.1 and Limine 12.9.4. Independent passphrase slot 0 retained, TPM token 1 owns slot 2. Full token private/public object blobs were filtered out before transfer.
- Current Intel min/max/boost remain 300 MHz. SDDM, sshd and cap service active. Deskflow TCP session and portal startup are observed; physical input delivery was not exercised.
- Normal UKI: 54,761,472 bytes; LTS: 330,795,520 bytes. First unprivileged shell glob could not traverse root-only ESP, so repeated inspection with exact privileged read-only paths; hashes and full initramfs file inventories acquired successfully.
- No boot entries, firmware variables, modules, GPU clocks, encryption metadata or SSH configuration changed. No reboot or rendering test run.
- Personal repository initialized on `research/omarchy-contributions`; upstream Omarchy checkout isolated on `research/tpm-proposal`. Git identity matches authenticated GitHub user ID and noreply identity. No commits yet.
- COCO tasks: research-ec0655 complete (spot-check read); evidence code-afed75, TPM code-61bd98, integration documentation task running. Resume by checking task metadata or process sessions, not repeating collection.
- Omarchy contribution skill allows agent-authored posts with explicit final approval and an actual model/harness footer. Hyprwm policy prohibits AI-written developer-facing communication; no Aquamarine issue prose will be drafted.

## 2026-11-29 — Verification and contribution packaging

- Earlier COCO evidence and TPM tasks hit usage limits after writing partial artifacts. Their artifacts were inspected and completed; no model downgrade was used. Subsequent jobs after quota reset completed documentation, policy audit, validator fixes, source provenance and reviews.
- Source provenance resolved: release-3 recipe at packaging revision `c7a1ef7f86cccab072fb11f22564862c03f50199` has SHA-256 `e18bebad791b79c5a51588a93f6b50a2e81037da9502b6f38eb9336ec083c417`, exactly the artifact's `.BUILDINFO` declaration. It pins Omarchy `ac2690cd7be4f47e4a255f5e2e78d904d436b068`. All 555 distributed commands match installed checksums and tagged raw blobs. The release-2 recipe was a false lead. Full build reproducibility and other installed paths remain outside this comparison.
- Corrected a historical overclaim: only the LTS dump has IPEHR `0x7a000004`; the two snapshots of the Wayland crash have different register values. NVIDIA unload independence is retained; instruction-level root cause is not established.
- Prepared i915 report, allowlisted scalar attachments, concise Omarchy discussion follow-up, detailed TPM integration proposal and topology-safe UKI benchmark proposal. Full GPU memory captures remain private.
- Implemented two offline tools: strict TPM migration/trial/rollback record validation and SHA-256 PCR7 replay/simple PolicyPCR comparison. No privileged installer or authenticated initrd collector is claimed.
- First review found six real issues: missing selected UKI profile, unverified PCR pair/policy consistency, x86 command-line size, reserved mapper, unverified resume offset and permissive numeric JSON parsing. Added regressions and fixed each. Resume configurations now fail closed pending measured support.
- Independent verification: 43 tests passed on Windows Python 3.13.6 and 3.14.2, and Linux Python 3.13.18 in a network-disabled, read-only Docker container. Container image digest `sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7`. No VM boot/TPM integration or actual GitHub CI run occurred.
- Final SSH safety check: same boot, unchanged normal/LTS UKI hashes, all min/max/boost limits still 300 MHz, sshd/SDDM/cap service active. An initial Windows text-mode newline translation broke the read-only check's heredoc; byte-mode input corrected it. No remote mutation occurred.
- Direct i915 duplicate search remains blocked by tracker access protection. Browser access host was unavailable. Record this limit instead of claiming no duplicate exists.
- Final review identified two further issues: valid numeric/null event cells in systemd exports and expiry during image hashing. Both were fixed with regression cases. Final suite: 46 passing tests on Windows Python 3.13.6/3.14.2 and Linux Python 3.13.18. The public audit tool independently reproduced the retained PCR comparison with seven extensions.
- Public staging audit checked known private identifiers, credential patterns, private paths and tracked Markdown links, with no findings. Public evidence manifest hashes Git-normalized exported bytes. This supplements individual inspection rather than proving arbitrary logs safe.
- Final local branch plan: documentation baseline on `research/omarchy-contributions`; tested offline components on `feat/tpm-validation`. The upstream checkout remains unmodified on `research/tpm-proposal`; proposal-first work is intentional because the current snapshot/restore integration is not implemented or boot-tested.
- Publication remains unauthorized. Do not push, create a hosted repository, post the discussion follow-up or file the i915 report without reviewing the exact artifacts and obtaining approval. Full GPU captures must remain private.

## 2026-11-29 — Publication authorized

- The user explicitly instructed publication after receiving the prepared repository and submission links. This supersedes the earlier publication hold for the audited repository and prepared upstream submissions.
- Publish the personal repository as `avanishkasar/omarchy-upstream-investigation`, post the prepared follow-up in Omarchy discussion #11391, and attempt the prepared i915 report through its official tracker. No Hyprwm developer communication is authorized by this workflow; its human-authorship policy remains applicable.
- Refresh before submission found discussion #11391 open with no comments and enhancement #15798 open. Keep complete GPU dumps and other private diagnostics local.

## 2026-11-29 — Publication outcomes

- Published the investigation repository with `main` as the default branch and preserved `feat/tpm-validation` and `research/omarchy-contributions`. [Public repository](https://github.com/avanishkasar/omarchy-upstream-investigation)
- Posted the approved TPM discussion follow-up, verified that GitHub displayed `avanishkasar` as the author, and linked the existing comment on issue #15798. [Posted follow-up](https://github.com/omacom/omarchy/discussions/11391#discussioncomment-20000929) · [Existing issue comment](https://github.com/omacom/omarchy/issues/15798#issuecomment-7251488670)
- All four GitHub CI jobs passed, with 46 tests per job across Ubuntu and Windows on Python 3.13 and 3.14. [GitHub Actions run](https://github.com/avanishkasar/omarchy-upstream-investigation/actions/runs/46269594087)
- The i915 report is public in the repository. Upstream filing and duplicate search remain pending. The official tracker returned an Anubis HTML challenge even for an API request with HTTP 200. The native and browser control host was unavailable, Opera did not respond before the deadline, and GitLab authentication was unavailable. [i915 report](submissions/i915/REPORT.md) · [Official tracker](https://gitlab.freedesktop.org/drm/i915/kernel/-/issues)
- The publication work made no laptop changes.
