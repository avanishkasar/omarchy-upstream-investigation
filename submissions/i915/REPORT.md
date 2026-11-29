# drm/i915: Comet Lake-U GT2 rcs0 preemption timeout in glmark2 on two kernels

Prepared November 29, 2026 for the [drm/i915 kernel tracker](https://gitlab.freedesktop.org/drm/i915/kernel/-/issues), following the [Intel reporting guide](https://drm.pages.freedesktop.org/intel-docs/how-to-file-i915-bugs.html). The tracker access challenge prevented live duplicate review. No new mainline or drm-tip reproduction was attempted: uncapping or deliberately crashing this working laptop requires separate authorization. The original complete error states and kernel logs are retained privately; the public attachments below deliberately exclude GPU memory and are incomplete for command-buffer diagnosis.

On a Lenovo IdeaPad S540 (81NG), an Iris build scene on standalone DRM timed out on rcs0. A separate off-screen Iris run on Wayland timed out after the NVIDIA modules had been unloaded. Expected behavior was scene completion or, on a GPU fault, recovery of the render engine. The Wayland incident required a physical power cycle. One later run completed two scenes with the GT limited to 300 MHz. The failing operating frequency and first affected kernel are unknown.

## System at capture

- Intel Core i7-10510U, Intel UHD Graphics (Comet Lake-U GT2), PCI `0000:00:02.0` `8086:9b41` rev 02, subsystem `17aa:3d9c`, i915. The second GPU is an NVIDIA GP108M GeForce MX250, `0000:02:00.0` `10de:1d13` rev a1. The collected desktop had Intel eDP connected and HDMI disconnected. DRM card and render-node numbers changed between boots.
- LTS capture on `6.18.57-2-lts`, with `intel_iommu=igfx_off`. Wayland captures on `7.2.15-4-omarchy`. Both capture contexts list Mesa and vulkan-intel `1:26.2.5-1`, Aquamarine `0.15.1-1` and Hyprland `0.56.2-4`. Both kernel logs report DMC `i915/kbl_dmc_ver1_04.bin` v1.4 and prior out-of-tree module loading. The Wayland boot had previously loaded NVIDIA 580xx. A boot that never loaded the proprietary driver would answer a different question.
- BIOS CNCN23WW dated 2022-12-23. The installed glmark2 package at collection was `2023.01-2`. The capped run printed glmark2 2023.01 and OpenGL ES 3.2 Mesa 26.2.5-arch1.1. [Package and kernel evidence](../../evidence/public/versions.txt)

## Historical commands and observations

**November 27, 09:01 IST, standalone DRM.** SDDM had been stopped. The privileged command record preserves the following argv. At 09:01:29, seven seconds after launch, the kernel reset rcs0 for a preemption timeout and recorded `9:1:85dffffb`. The error state gives approximately 6.82 s total active-context runtime. This value is GPU context accounting, distinct from wall time. [LTS register selection](../../evidence/public/lts-drm.txt)

```sh
/usr/bin/timeout 45s env LIBGL_ALWAYS_SOFTWARE=false MESA_LOADER_DRIVER_OVERRIDE=iris glmark2-es2-drm --off-screen --frame-end finish -b build:use-vbo=true
```

At 09:01:57 the journal recorded a second invocation using FIFO presentation. At 09:02:01 it recorded a preemption timeout, a reset-request timeout and `9:1:f19f3ffc`. A stopped heartbeat and chip-reset attempt followed. The retained LTS error state carries the **first** ecode. An earlier software-GL DRM invocation had instead died with SIGSEGV. The surviving records do not establish exit status or a completed software control for every invocation.

```sh
/usr/bin/timeout 30s env MESA_LOADER_DRIVER_OVERRIDE=iris glmark2-es2-drm --swap-mode fifo --frame-end finish -b build:use-vbo=true
```

**17:56–17:57 IST, Wayland, NVIDIA unloaded.** The recovery helper ran `modprobe -r nvidia_drm nvidia_uvm nvidia_modeset nvidia`. Kernel messages confirm unload activity. The contemporaneous note identifies the workload as `glmark2-es2-wayland --off-screen` on Iris. Additional launch arguments and environment for this run are unavailable. At 17:57:05 the Intel engine timed out with `9:1:878abff9`. The log shows repeated reset timeouts and a stopped heartbeat. The operator recorded TLB invalidation timeouts, freeze and power cycle. A second snapshot seconds later has the same benchmark process, reset count 1 and ecode `9:1:eed7efff`. These are two snapshots of the same incident. The first and follow-up IPEHRs are `0x78550003` and `0x11001001`, respectively. Only the LTS snapshot has `0x7a000004`. [First Wayland header](../../evidence/public/omarchy-wayland-first.txt) · [Follow-up header](../../evidence/public/omarchy-wayland-followup.txt)

**20:53 IST, stock1150 and cap300 comparison.** Stock1150 denotes the observed GT policy of min/max/boost 300/1150/1150 MHz (RPn/RP0 300/1150). There is no clock sample at either earlier failure. For cap300 the script checked the Intel PCI path and Wayland socket, armed and verified a 45 s restore timer, installed an exit trap, then set and read back 300/300/300. The saved command uses the session's Wayland display, shown here with its recorded variable assignment.

```sh
display=$(systemctl --user show-environment | sed -n 's/^WAYLAND_DISPLAY=//p')
timeout --kill-after=3s 25s env -u LIBGL_ALWAYS_SOFTWARE -u GBM_ALWAYS_SOFTWARE -u GALLIUM_DRIVER \
  DRI_PRIME=pci-0000_00_02_0 __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json \
  XDG_RUNTIME_DIR="/run/user/$(id -u)" WAYLAND_DISPLAY="$display" \
  stdbuf -oL -eL glmark2-es2-wayland --off-screen -b build -b texture || rc=$?
```

One 800×600 trial on Mesa Intel UHD (CML GT2) completed build at 3313 FPS and texture at 2617 FPS, score 2964, exit 0. The journal notes no reset in the trial window. The log ends with 300/1150/1150 restored. The score describes the completed run only. Backend, presentation, scene selection, duration and boot/module history differ across trials. There is no matched stock-frequency run of this exact invocation, frequency sweep, failure rate or last-known-good kernel.

**Subsequent observations.** An uncapped application hang was recorded on November 28. A 300 MHz service was then enabled before SDDM. A later boot recorded another timeout at monotonic 480.874 s, about 0.665 s after that service deactivated. Its stop action requests 1150 MHz. The instantaneous clock at the timeout is unknown. Later collection found the three policy knobs at 300 MHz and Intel rendering the desktop. Long-term stability and the initiating fault remain open.

## Evidence and diagnostic question

The linked attachments contain individual allowlisted scalars with source line numbers and SHA-256 hashes of the private originals. They establish engine, ecode, register differences and reset counts. They omit ring contents, batch buffers, addresses and context state, so a maintainer cannot decode the submitted command sequence from these attachments. Which additional **non-memory** fields from the existing captures would help distinguish engine recovery failure from the initiating fault? No fresh crash test was performed.

Source locators for the retained records (physical lines, times in IST):

- LTS capture at 09:02:13, `context.txt` 1–6, `journal-tail.txt` 345–356 and 369–400, `dmesg.txt` 800–803 and 829, `card1-error.txt` 1–20, 63–82 and 100.
- Wayland capture at 17:57:16, `context.txt` 1–6, `journal-tail.txt` 384–401, `dmesg.txt` 869–872 and 898. Follow-up at 17:57:31, `card2-error.txt` 1–18 and 63–82. Recovery journal 13–17, 37, 60 and 66–73.
- Archived `13-intel-frequency-test.sh` 9–35 and `13-intel-frequency-test.log` 1–23. Inventory 3334–3336 and 3396–3398, current kernel log 46, desktop snapshot 35–53. Boot excerpts `journal-boot--8.txt` 7–8 and `journal-boot--5.txt` 7–9 and 16. These locators identify private records without attaching them.
