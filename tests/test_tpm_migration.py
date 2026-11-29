"""Synthetic protocol records. No firmware, block devices or host services."""

import hashlib
import io
import json
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, BinaryIO
from unittest.mock import patch
from uuid import UUID

COMPONENT = Path(__file__).resolve().parents[1] / "submissions" / "omarchy-tpm"
sys.path.insert(0, str(COMPONENT))
import validate_tpm as v  # noqa: E402 - the submission directory is not a Python package.

Record = dict[str, Any]
VOLUME = str(UUID(int=101))
PRE_BOOT = str(UUID(int=102))
NEW_BOOT = str(UUID(int=103))
NOW = 1_800_000_000
# Fixed SHA-256 PolicyPCR vector for the two synthetic measurements in fixture().
POLICY_DIGEST = "0deac6cf738400c1e9be3c1b58497789d99fe49a4ad5ed9af83427b308e58046"


def sha(value: str) -> str:
    return hashlib.sha256(value.encode("ascii")).hexdigest()


def fixture(issued: int = NOW) -> Record:
    cmdline = f"rd.luks.name={VOLUME}=trialroot root=/dev/mapper/trialroot rootflags=subvol=@"
    crypttab = f"# synthetic root\ntrialroot UUID={VOLUME} none luks,tpm2-device=auto\n"
    inputs = {key: sha(key) for key in v.INPUTS.split()}
    inputs.update(cmdline=sha(cmdline), crypttab=sha(crypttab))
    return {
        "version": 1, "backend": "limine", "volume": VOLUME, "pre_boot": PRE_BOOT,
        "context": {"platform": "x86", "firmware": "uefi", "format": "luks2", "managed": ["limine"],
                    "root": "live", "loader_transition": "idle", "restore": "idle"},
        "challenge": sha("unique challenge"), "issued": issued, "expires": issued + 300,
        "entry": "one-shot-abc", "selected_profile": 0, "trial_sha256": sha("synthetic trial bytes"), "inputs": inputs,
        "config": {"cmdline": cmdline, "crypttab": crypttab, "mapper": "trialroot"},
        "policy": {"mode": "direct-7+11", "bank": "sha256", "secure_boot": "enforcing",
                   "expected_policy_sha256": POLICY_DIGEST,
                   "pcr7": sha("expected policy state"), "pcr11": sha("expected unlock phase")},
        "enrollment": {"type": "systemd-tpm2", "keyslots": ["8"], "tpm2-pcr-bank": "sha256",
                       "tpm2-pcrs": [7, 11], "tpm2-policy-hash": POLICY_DIGEST,
                       "before_slots": ["4"], "before_tokens": []},
        "owned": {"token": 6, "slot": 8, "token_sha256": sha("created token"), "slot_sha256": sha("slot")},
        "recovery": {"kind": "passphrase", "slot": 4, "slot_sha256": sha("password slot"),
                     "entry": "known-good", "image_sha256": sha("recovery image"),
                     "credential_tested": True, "boot_tested": True},
        "source_hooks": "base udev plymouth keyboard keymap consolefont block encrypt filesystems fsck btrfs-overlayfs".split(),
        "built_hooks": "base systemd plymouth keyboard sd-vconsole block sd-encrypt filesystems fsck sd-btrfs-overlayfs".split(),
        "capabilities": sorted(v.REQUIRED_CAPS),
    }


def trial(m: Record) -> tuple[Record, Record]:
    r = {key: m[key] for key in ("version", "entry", "selected_profile", "volume",
                                  "challenge", "trial_sha256", "policy")}
    r.update(m["owned"], boot=NEW_BOOT, captured=m["issued"] + 1, phase="initrd",
             source="root-activation-v1", events=["root-closed", "exclusive-systemd-tpm2-attempt",
                                                "owned-slot-activated-root", "mounted-same-live-root"])
    s = {"phase": "armed", "manifest_sha256": v.fingerprint(m), "current_boot": NEW_BOOT,
         "receipt_sha256": v.fingerprint(r), "inputs": m["inputs"].copy(), "recovery": m["recovery"].copy(),
         "spent_boots": [], "spent_challenges": [], "spent_images": []}
    return s, r


def inventory(m: Record) -> Record:
    return {"manifest_sha256": v.fingerprint(m), "phase": "fallback-confirmed", "volume": VOLUME,
            "recovery": m["recovery"].copy(), "slots": {"4": sha("password slot"), "8": sha("slot")},
            "tokens": {"6": {"type": "systemd-tpm2", "sha256": sha("created token"), "slots": ["8"]}}}


class ManifestTests(unittest.TestCase):
    def test_maps_legacy_hooks_and_preserves_optional_drivers(self) -> None:
        m = fixture()
        m["source_hooks"][4:4] = ["autodetect", "modconf", "kms"]
        m["built_hooks"][4:4] = ["autodetect", "modconf", "kms"]
        self.assertEqual(v.manifest(m), m["built_hooks"])

    def test_current_layout_and_unknown_hooks_block_conversion(self) -> None:
        for hook in ("omarchy-snapshot-overlay", "omarchy-restore", "omarchy-splash", "asahi", "custom"):
            m = fixture()
            m["source_hooks"].insert(-1, hook)
            with self.subTest(hook=hook), self.assertRaises(v.Invalid):
                v.manifest(m)

    def test_mixed_init_missing_or_duplicate_hooks(self) -> None:
        for before, after in (("encrypt", "sd-encrypt"), ("udev", "systemd"), ("block", "encrypt"),
                              ("keyboard", "autodetect")):
            m = fixture()
            m["source_hooks"][m["source_hooks"].index(before)] = after
            with self.subTest(after=after), self.assertRaises(v.Invalid):
                v.manifest(m)

    def test_wrong_storage_order_or_built_hooks(self) -> None:
        for field in ("source_hooks", "built_hooks"):
            m = fixture()
            m[field].reverse()
            with self.subTest(field=field), self.assertRaises(v.Invalid):
                v.manifest(m)

    def test_resume_with_unmeasured_offset_is_ineligible(self) -> None:
        m = fixture()
        m["source_hooks"].insert(-3, "resume")
        with self.assertRaises(v.Invalid):
            v.manifest(m)
        m["config"]["cmdline"] += " resume=/dev/mapper/trialroot resume_offset=99"
        m["inputs"]["cmdline"] = sha(m["config"]["cmdline"])
        with self.assertRaises(v.Invalid):
            v.manifest(m)
        m["capabilities"].append("systemd-hibernate-resume")
        with self.assertRaises(v.Invalid):
            v.manifest(m)

    def test_image_dependencies_are_mandatory(self) -> None:
        for cap in ("cryptsetup-generator", "tpm2-tss", "tpm2-transport", "legacy-snapshot-overlay-unit"):
            m = fixture()
            m["capabilities"].remove(cap)
            with self.subTest(cap=cap), self.assertRaises(v.Invalid):
                v.manifest(m)

    def test_crypttab_must_enable_tpm_on_exact_root(self) -> None:
        for row in (f"trialroot UUID={VOLUME} none luks", f"wrong UUID={VOLUME} none luks,tpm2-device=auto",
                    f"trialroot UUID={VOLUME} /some/key luks,tpm2-device=auto",
                    f"trialroot UUID={VOLUME} none luks,tpm2-device=auto,password-cache=yes",
                    f"trialroot UUID={VOLUME} none luks,tpm2-device=auto\n" * 2):
            m = fixture()
            m["config"]["crypttab"] = row
            m["inputs"]["crypttab"] = sha(row)
            with self.subTest(row=row), self.assertRaises(v.Invalid):
                v.manifest(m)

    def test_cmdline_conflicts_even_if_hash_matches(self) -> None:
        for arg in ("root=/dev/other", "rootflags=subvol=@snapshot", "rd.luks.key=/some/key",
                    "rd.luks.options=tpm2-device=auto", "init=/bin/sh", "rootflags=subvol=@",
                    "resume_offset=99", "resume=/dev/mapper/trialroot"):
            m = fixture()
            m["config"]["cmdline"] += " " + arg
            m["inputs"]["cmdline"] = sha(m["config"]["cmdline"])
            with self.subTest(arg=arg), self.assertRaises(v.Invalid):
                v.manifest(m)

    def test_x86_cmdline_budget_includes_terminating_nul(self) -> None:
        m = fixture()
        first, rest = m["config"]["cmdline"].split(" ", 1)
        for length in (2047, 2048, 2204):
            cmdline = first + " " * (length - len(first) - len(rest)) + rest
            m["config"]["cmdline"] = cmdline
            m["inputs"]["cmdline"] = sha(cmdline)
            with self.subTest(length=length):
                if length == 2047:
                    v.manifest(m)
                else:
                    with self.assertRaises(v.Invalid):
                        v.manifest(m)

    def test_cmdline_disallows_control_characters(self) -> None:
        for control in ("\n", "\r", "\r\n", "\t", "\v", "\x00", "\x7f"):
            m = fixture()
            m["config"]["cmdline"] += control
            m["inputs"]["cmdline"] = sha(m["config"]["cmdline"])
            with self.subTest(control=control), self.assertRaises(v.Invalid):
                v.manifest(m)

    def test_control_node_is_ineligible_as_root_mapper(self) -> None:
        m = fixture()
        m["config"]["mapper"] = "control"
        for field in ("cmdline", "crypttab"):
            m["config"][field] = m["config"][field].replace("trialroot", "control")
            m["inputs"][field] = sha(m["config"][field])
        with self.assertRaises(v.Invalid):
            v.manifest(m)

    def test_enrolled_digest_must_be_derived_from_both_pcrs(self) -> None:
        for pcr in ("pcr7", "pcr11"):
            m = fixture()
            m["policy"][pcr] = sha("different measurement")
            with self.subTest(pcr=pcr), self.assertRaises(v.Invalid):
                v.verify_trial(m, *trial(m), NOW + 5)

    def test_policy_and_credential_gates(self) -> None:
        for group, key, value in (("policy", "pcr11", ""), ("policy", "mode", "signed-11"),
                                  ("policy", "secure_boot", "disabled"), ("policy", "mode", "pcr7-only"),
                                  ("policy", "bank", "sha1"), ("recovery", "slot", 8),
                                  ("recovery", "boot_tested", False), ("recovery", "credential_tested", 1),
                                  ("recovery", "entry", "ONE-SHOT-ABC"),
                                  ("recovery", "image_sha256", sha("synthetic trial bytes"))):
            m = fixture()
            m[group][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(v.Invalid):
                v.manifest(m)

    def test_malformed_records_fail_closed(self) -> None:
        for key, value in (("version", True), ("extra", "ignored"), ("source_hooks", {}),
                           ("volume", "-"), ("entry", "../escape"), ("expires", NOW + 86400)):
            m = fixture()
            m[key] = value
            with self.subTest(key=key), self.assertRaises(v.Invalid):
                v.manifest(m)

    def test_enrollment_inventory_must_match_policy_and_new_ids(self) -> None:
        for key, value in (("before_tokens", ["6"]), ("before_slots", ["4", "8"]), ("before_slots", []),
                           ("keyslots", ["4"]), ("tpm2-pcrs", []), ("tpm2-pcrs", [7]),
                           ("tpm2-pcrs", [7.0, 11]), ("tpm2-policy-hash", sha("other policy"))):
            m = fixture()
            m["enrollment"][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(v.Invalid):
                v.manifest(m)

    def test_loader_switch_or_snapshot_is_ineligible(self) -> None:
        for key, value in (("managed", ["limine", "systemd-boot"]), ("loader_transition", "promoted"),
                           ("restore", "staged"), ("root", "snapshot"), ("firmware", "bios")):
            m = fixture()
            m["context"][key] = value
            with self.subTest(key=key), self.assertRaises(v.Invalid):
                v.manifest(m)

    def test_json_reader_rejects_duplicates_floats_and_malformed_input(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "record.json"
            for raw in (b'{"tokens":{"a":0,"a":1}}', b'{"bad":NaN}', b'{"bad":Infinity}',
                        b'{"bad":-Infinity}', b'{"bad":1e9999}', b'{"bad":1.0}', b'{"bad":1e0}',
                        b'[]', b'\xff'):
                path.write_bytes(raw)
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    v.read_record(path)


class TrialTests(unittest.TestCase):
    def test_profile_must_be_present_in_armed_plan_and_receipt(self) -> None:
        for missing in (("plan",), ("receipt",), ("plan", "receipt")):
            m = fixture()
            s, r = trial(m)
            if "plan" in missing:
                del m["selected_profile"]
            if "receipt" in missing:
                del r["selected_profile"]
            s.update(manifest_sha256=v.fingerprint(m), receipt_sha256=v.fingerprint(r))
            with self.subTest(missing=missing), self.assertRaises(v.Invalid):
                v.verify_trial(m, s, r, NOW + 5)

    def test_selected_profile_is_an_exact_integer_on_both_sides(self) -> None:
        for planned, observed in ((0, 1), (1, True), (False, 0), (1, 1.0), (-1, -1)):
            m = fixture()
            m["selected_profile"] = planned
            s, r = trial(m)
            r["selected_profile"] = observed
            s["receipt_sha256"] = v.fingerprint(r)
            with self.subTest(planned=planned, observed=observed), self.assertRaises(v.Invalid):
                v.verify_trial(m, s, r, NOW + 5)

    def test_fresh_matched_receipt(self) -> None:
        for profile in (0, 1):
            m = fixture()
            m["selected_profile"] = profile
            with self.subTest(profile=profile):
                v.verify_trial(m, *trial(m), NOW + 5)

    def test_authenticated_receipt_still_needs_positive_exclusive_provenance(self) -> None:
        m = fixture()
        for event in ("TPM2 detected", "password", "manual", "keyfile", "other-token", "policy-rejected"):
            for position in (1, 2):
                s, r = trial(m)
                r["events"].insert(position, event)
                s["receipt_sha256"] = v.fingerprint(r)
                with self.subTest(event=event, position=position), self.assertRaises(v.Invalid):
                    v.verify_trial(m, s, r, NOW + 2)
        for events in ([], ["Finished Cryptography Setup"], ["mounted-same-live-root"]):
            s, r = trial(m)
            r["events"] = events
            s["receipt_sha256"] = v.fingerprint(r)
            with self.subTest(events=events), self.assertRaises(v.Invalid):
                v.verify_trial(m, s, r, NOW + 2)

    def test_cannot_substitute_or_reuse_receipt(self) -> None:
        m = fixture()
        for key, value in (("current_boot", PRE_BOOT), ("spent_boots", [NEW_BOOT]),
                           ("spent_challenges", [m["challenge"]]), ("spent_images", [m["trial_sha256"]]),
                           ("receipt_sha256", sha("foreign receipt")), ("manifest_sha256", sha("foreign plan")),
                           ("phase", "rolled-back")):
            s, r = trial(m)
            s[key] = value
            with self.subTest(key=key), self.assertRaises(v.Invalid):
                v.verify_trial(m, s, r, NOW + 2)

    def test_matching_hash_cannot_authorize_wrong_subject_or_method(self) -> None:
        m = fixture()
        for key, value in (("boot", PRE_BOOT), ("phase", "userspace"), ("source", "journal"),
                           ("trial_sha256", sha("other")), ("entry", "default"), ("challenge", sha("old")),
                           ("volume", PRE_BOOT), ("token", False), ("slot", 7), ("slot_sha256", sha("reused"))):
            s, r = trial(m)
            r[key] = value
            s["receipt_sha256"] = v.fingerprint(r)
            with self.subTest(key=key), self.assertRaises(v.Invalid):
                v.verify_trial(m, s, r, NOW + 2)

    def test_expiry_and_order(self) -> None:
        m = fixture()
        for captured, now in ((NOW, NOW + 2), (NOW + 2, NOW + 1), (NOW + 1, NOW + 301)):
            s, r = trial(m)
            r["captured"] = captured
            s["receipt_sha256"] = v.fingerprint(r)
            with self.subTest(captured=captured, now=now), self.assertRaises(v.Invalid):
                v.verify_trial(m, s, r, now)

    def test_kernel_profile_header_or_recovery_drift(self) -> None:
        m = fixture()
        for field in m["inputs"]:
            s, r = trial(m)
            s["inputs"][field] = sha("updated")
            with self.subTest(field=field), self.assertRaises(v.Invalid):
                v.verify_trial(m, s, r, NOW + 2)
        s, r = trial(m)
        s["recovery"]["credential_tested"] = 1
        with self.assertRaises(v.Invalid):
            v.verify_trial(m, s, r, NOW + 2)

    def test_cli_hashes_supplied_image_bytes(self) -> None:
        m = fixture(int(time.time()) - 10)
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp, name) for name in ("plan", "state", "receipt", "image")]
            for path, record in zip(paths, (m, *trial(m))):
                path.write_text(json.dumps(record), encoding="utf-8")
            cmd = [sys.executable, "-B", str(COMPONENT / "validate_tpm.py"), "trial", *map(str, paths)]
            for content, expected in (("synthetic trial bytes", 0), ("replacement bytes", 1)):
                paths[-1].write_bytes(content.encode("ascii"))
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, expected, result.stderr)

    def test_cli_rejects_expiry_during_image_hashing(self) -> None:
        m = fixture()
        expires = m["expires"]
        now = expires - 1
        file_digest = hashlib.file_digest

        def hash_then_advance_clock(stream: BinaryIO, algorithm: str) -> object:
            nonlocal now
            result = file_digest(stream, algorithm)
            now = expires + 1
            return result

        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp, name) for name in ("plan", "state", "receipt", "image")]
            for path, record in zip(paths, (m, *trial(m))):
                path.write_text(json.dumps(record), encoding="utf-8")
            paths[-1].write_bytes(b"synthetic trial bytes")
            with (
                patch.object(sys, "argv", [v.__file__, "trial", *map(str, paths)]),
                patch.object(v.time, "time", side_effect=lambda: now),
                patch.object(v.hashlib, "file_digest", side_effect=hash_then_advance_clock),
                redirect_stdout(io.StringIO()) as stdout,
                redirect_stderr(io.StringIO()) as stderr,
            ):
                self.assertEqual(v.main(), 1)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("stale or future evidence", stderr.getvalue())


class RollbackTests(unittest.TestCase):
    def test_interrupted_unlink_and_slot_removal(self) -> None:
        m = fixture()
        i = inventory(m)
        self.assertEqual(v.cleanup_status(m, i), "owned token and slot present")
        i["phase"] = "unlink-intent"
        del i["tokens"]["6"]
        self.assertEqual(v.cleanup_status(m, i), "owned slot remains after unlink")
        del i["slots"]["8"]
        with self.assertRaises(v.Invalid):
            v.cleanup_status(m, i)
        for phase in ("erase-slot-intent", "removed"):
            i["phase"] = phase
            self.assertEqual(v.cleanup_status(m, i), "cleanup already satisfied")

    def test_reused_referenced_or_missing_slot(self) -> None:
        m = fixture()
        for key, value in (("8", sha("reused")), ("4", sha("replaced"))):
            i = inventory(m)
            i["slots"][key] = value
            with self.subTest(key=key), self.assertRaises(v.Invalid):
                v.cleanup_status(m, i)
        i = inventory(m)
        i["tokens"]["7"] = i["tokens"]["6"].copy()
        with self.assertRaises(v.Invalid):
            v.cleanup_status(m, i)
        del i["slots"]["8"]
        with self.assertRaises(v.Invalid):
            v.cleanup_status(m, i)

    def test_token_reappears_or_changes(self) -> None:
        m = fixture()
        for key, value in (("type", "other"), ("sha256", sha("new token")), ("slots", ["4"])):
            i = inventory(m)
            i["tokens"]["6"][key] = value
            with self.subTest(key=key), self.assertRaises(v.Invalid):
                v.cleanup_status(m, i)
        i = inventory(m)
        for phase in ("removed", "erase-slot-intent", "trial"):
            i["phase"] = phase
            with self.subTest(phase=phase), self.assertRaises(v.Invalid):
                v.cleanup_status(m, i)

    def test_foreign_unrelated_token_is_preserved(self) -> None:
        m = fixture()
        i = inventory(m)
        i["slots"]["3"] = sha("foreign slot")
        i["tokens"]["9"] = {"type": "systemd-tpm2", "slots": ["3"], "sha256": sha("foreign token")}
        before = json.dumps(i, sort_keys=True)
        self.assertEqual(v.cleanup_status(m, i), "owned token and slot present")
        self.assertEqual(json.dumps(i, sort_keys=True), before)
