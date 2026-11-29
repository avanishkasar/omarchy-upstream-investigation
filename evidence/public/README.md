# Public evidence selection

The three register files contain individual allowlisted scalars from separate retained i915 error-state snapshots. The two Wayland snapshots belong to one incident. Each file identifies the SHA-256 of its private original and the original line numbers. `versions.txt` records selected package versions and kernel identity. `tpm-policy-comparison.json` records the identifier-free output of the offline PCR audit against the retained measurements.

These are incomplete diagnostic attachments. Ring and batch buffers, GPU addresses, context images, encoded memory pages and full session logs are excluded. The retained complete captures stay outside Git. Additional fields require individual inspection; arbitrary encoded GPU memory is not made safe by removing names or addresses from nearby text.

The [incident report](../../submissions/i915/REPORT.md) explains the reproduction history and diagnostic limits. [Provenance](../../docs/PROVENANCE.md) distinguishes operator notes, recorded command results and present-day inspection. `manifest.json` records hashes of this public selection; it does not authenticate the original collection or prove a root cause.
