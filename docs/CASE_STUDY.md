# Recovering an encrypted hybrid-graphics laptop

In November 2026, a Lenovo IdeaPad S540 could reach a software-rendered desktop while Intel hardware rendering repeatedly timed out. Graphics recovery also depended on getting through encrypted boot. The evidence supports separate conclusions about render-engine recovery, early root activation and image size. [System versions](../evidence/public/versions.txt) · [Chronology](EXPERIMENT_TIMELINE.md)

## What the graphics trials isolated

On the LTS kernel, an off-screen Iris build scene using standalone DRM timed out on rcs0 with the display manager stopped. A later Wayland workload on the Omarchy kernel timed out after NVIDIA module unload. Captures seconds apart on Wayland show different IPEHR values in the same incident, `0x78550003` then `0x11001001`. The LTS capture alone shows `0x7a000004`. The three snapshots therefore cannot support a common stalled-instruction diagnosis. The module history also leaves open what would happen on a boot that had never loaded NVIDIA. [Historical commands and registers](../submissions/i915/REPORT.md)

One short off-screen run completed the build and texture scenes with minimum, maximum and boost set to 300 MHz. It had different workload and boot conditions from the failures. The stock 1150 MHz value was the policy maximum. The instantaneous clock at either failure was never sampled. At the November 29 collection, the cap service was active, all three settings read 300 MHz and the compositor log identified Mesa Intel CML GT2. SDDM and sshd were active. Deskflow had an established TCP connection, while physical keyboard and pointer delivery remained untested. [Timeline](EXPERIMENT_TIMELINE.md) · [Collection provenance](PROVENANCE.md)

## Why root failed to open

The first broken image paired BusyBox init with the systemd encryption hook. Inspection found neither a usable legacy unlock script nor the systemd activation path. A separately built systemd image reached cryptsetup, which rejected the TPM policy before password recovery. Later fast boots are consistent with unattended unlock, but their records do not identify the opening credential. The most recent captured boot again recorded policy rejection. The November 27 PCR 7 value reconstructs the enrolled policy, and the November 29 value does not. Determining which event changed requires evidence from the enrollment boot. [Boot evidence](../submissions/omarchy-tpm/FOLLOW_UP.md) · [Offline PCR findings](TPM_PCR_FINDINGS.md)

## What the smaller image established

Local settings moved NVIDIA out of the normal early graphics path and included i915. Subsequent inspection measured the normal UKI at **54,761,472 bytes** and the LTS UKI at **330,795,520 bytes**. These are separate kernel images. The archived inventory does not supply a same-kernel before-and-after pair. Adjacent boots took 26.410 s and 14.253 s, including loader times of 15.314 s and 3.681 s. The menu timeout changed from five seconds to two, alongside the image change. Neither the timings nor the two retained file sizes isolate a causal effect. [Measurement provenance](PROVENANCE.md) · [Controlled benchmark design](../submissions/omarchy-uki/PROPOSAL.md)
