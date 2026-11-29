# PCR 7 drift after encrypted-boot recovery

**The November 27 journaled PCR 7 value reconstructs the enrolled policy digest. The November 29 observed value and every prefix of that boot's PCR 7 event sequence fail the same comparison.** This establishes a change in measured state. The missing enrollment-time event log prevents identification of the first changed event.

## Evidence

1. The filtered LUKS header showed TPM token 1 referencing slot 2, with the original passphrase in slot 0 retained. The token selected SHA-256 PCR 7. Secure Boot was disabled. These slot numbers describe this historical header only. [Collection provenance](PROVENANCE.md)
2. On November 29, systemd-pcrlock reported agreement between its replay and the observed PCR 7. An independent replay started with 32 zero bytes and applied seven extensions in order. Its final digest matched the observed register. The userspace OS separator was included. [systemd-pcrlock manual](https://www.freedesktop.org/software/systemd/man/latest/systemd-pcrlock.html)
3. The simple PolicyPCR digest derived from the November 27 journal value matched the enrolled digest. Applying the same calculation at each current event boundary produced no match. Stopping the replay before the current OS separator therefore cannot recover the historical policy. The historical and current values are postboot measurements. Neither establishes which credential opened root or the exact state during each attempted unseal. [Boot sequence](../submissions/omarchy-tpm/FOLLOW_UP.md)

## Reconstruction

For each extending PCR 7 event, set `PCR = SHA256(previous_PCR || event_SHA256)`. The log supplies an already measured event digest. Informational `EV_NO_ACTION` records and extensions to other PCRs leave this register alone.

For a new SHA-256 policy session with one PolicyPCR assertion, hash the concatenation below. The integers use big-endian TPM wire encoding. The PCR selection and its bit mask are public protocol constants. The inner hash covers the raw 32-byte PCR value. This encoding follows systemd's `tpm2_calculate_policy_pcr`. [systemd TPM utility source](https://github.com/systemd/systemd/blob/main/src/shared/tpm2-util.c)

```text
32 zero bytes                            initial policy digest
00 00 01 7f                              TPM_CC_PolicyPCR
00 00 00 01  00 0b  03  80 00 00         one selection, SHA-256, PCR 7
SHA256(PCR7)                             digest of selected PCR bytes
```

## Run the audit

Supply two local UTF-8 JSON files. The first is a single JSON document from `systemd-pcrlock log --json=short`, containing a `log` event array and a `pcrs` summary array with `observedSHA256` for PCR 7. Preserve event order. A concatenated shell transcript is invalid input. The second file describes a single direct policy with no additional assertions, signed branches or PIN. The example below uses **synthetic** data from the regression suite. [Audit tool](../tools/pcr_policy_audit.py) · [Known vectors](../tests/test_pcr_policy_audit.py)

```json
{
  "mode": "simple-policy-pcr",
  "bank": "sha256",
  "pcrs": [7],
  "historical_pcr7": "bb2275c49f28ad52cae6d55e34a974a58c7a3ba26f976e8ecbbe7a536918dc73",
  "expected_policy_digest": "fcdeb7dd75c4cf81c0bb19f1c6fcd1f1585401c9b49141de6a425ba1d2d29475"
}
```

```powershell
python tools/pcr_policy_audit.py events.json policy.json
```

The output contains the number of extensions, replay agreement with the supplied observation, and three policy comparisons against the expected digest. They cover the observed PCR, the historical PCR, and any replay prefix (including the initial and final states). For the retained records the count was seven, with replay agreement true, observed match false, historical match true and prefix match false. The [public result](../evidence/public/tpm-policy-comparison.json) omits raw measurements and records the private export's digest.

A completed comparison exits 0 even when a value differs. Invalid or unreadable input exits 2. File limits are 16 MiB for the log and 4 KiB for the policy. The tool checks consistency of supplied records. Authenticating a log, confirming how a token was enrolled, and identifying the credential that opened a volume require separate evidence. The proposed migration validator uses a different, stricter policy. [Migration verifier contract](../submissions/omarchy-tpm/PROPOSAL.md)
