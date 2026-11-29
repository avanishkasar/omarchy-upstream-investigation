"""Offline consistency checks on trusted records for the proposed Omarchy trial protocol (v1)."""

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID


class Invalid(ValueError):
    """An input cannot support the requested decision."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise Invalid(message)


def reject_noninteger(_: str) -> NoReturn:
    raise Invalid("JSON numbers must be integers")


def unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON field")
        result[key] = value
    return result


def read_record(path: Path) -> dict[str, Any]:
    with path.open("rb") as stream:
        raw = stream.read(1_048_577)
    require(len(raw) <= 1_048_576, "record exceeds 1 MiB")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys,
                      parse_float=reject_noninteger, parse_constant=reject_noninteger)
    require(isinstance(data, dict), "expected a JSON object")
    return data


def fingerprint(record: dict[str, Any]) -> str:
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("ascii")).hexdigest()


def fields(record: Any, names: str) -> None:
    require(isinstance(record, dict) and set(record) == set(names.split()), "missing or unknown record fields")


def number(value: Any, low: int, high: int) -> None:
    require(type(value) is int and low <= value <= high, "integer outside supported range")


def digest(value: Any) -> None:
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None
            and value != "0" * 64, "expected nonzero lowercase SHA-256 value")


def identifier(value: Any) -> None:
    require(isinstance(value, str) and re.fullmatch("[0-9a-f-]{36}", value) is not None,
            "expected a canonical UUID")
    try:
        parsed = UUID(value)
    except ValueError as exc:
        raise Invalid("invalid UUID") from exc
    require(str(parsed) == value and parsed.int != 0, "invalid UUID")


def names(value: Any) -> list[str]:
    require(isinstance(value, list) and all(type(item) is str for item in value), "expected string array")
    require(len(value) == len(set(value)), "duplicate array entry")
    return value


# This profile describes the legacy overlay implementation only. The current
# Omarchy restore and overlay runscripts have no validated systemd counterpart.
PASSTHROUGH = {"base", "autodetect", "microcode", "modconf", "kms", "keyboard",
               "block", "filesystems", "fsck", "plymouth"}
REPLACE = {"udev": "systemd", "encrypt": "sd-encrypt", "keymap": "sd-vconsole",
           "btrfs-overlayfs": "sd-btrfs-overlayfs"}


def map_hooks(source: Any) -> list[str]:
    hooks = names(source)
    required = {"base", "udev", "keyboard", "keymap", "block", "encrypt", "filesystems",
                "fsck", "btrfs-overlayfs", "plymouth"}
    require(required <= set(hooks), "incomplete legacy hook profile")
    require("resume" not in hooks, "resume requires independent swapfile measurement")
    require(set(hooks) <= PASSTHROUGH | REPLACE.keys() | {"consolefont"},
            "unsupported source hook requires integration review")
    require(hooks[0] == "base", "base must be first")
    order = ["base", "udev", "plymouth", "block", "encrypt", "filesystems", "fsck", "btrfs-overlayfs"]
    require([h for h in hooks if h in order] == order, "invalid storage or splash hook order")
    require(hooks.index("udev") < hooks.index("keyboard") < hooks.index("keymap") < hooks.index("encrypt"),
            "keyboard and console configuration must precede unlock")
    return [REPLACE.get(h, h) for h in hooks if h != "consolefont"]


# Capability inventory from inspection of the final, extracted trial image.
# Each name denotes a resolved dependency, including its libraries or enabled
# unit edges. It is deliberately separate from the requested mkinitcpio hooks.
REQUIRED_CAPS = {"systemd-init", "cryptsetup-generator", "cryptsetup-service", "systemd-tpm2-plugin",
                 "tpm2-transport", "tpm2-tss", "keyboard-vconsole", "plymouth-password-agent",
                 "root-crypttab-tpm2", "root-cmdline", "legacy-snapshot-overlay-unit", "btrfs"}
INPUTS = "kernel initcpio cmdline crypttab profiles restore_state boot_chain luks_header"


def direct_policy_digest(pcr7: str, pcr11: str) -> str:
    """Compute a single SHA-256 PolicyPCR from validated hex measurements."""
    composite = hashlib.sha256(bytes.fromhex(pcr7) + bytes.fromhex(pcr11)).digest()
    # systemd tpm2_calculate_policy_pcr marshals the command and TPML_PCR_SELECTION
    # before appending the raw composite. One SHA-256 bank, three bytes selecting 7 and 11.
    # https://github.com/systemd/systemd/blob/v258/src/shared/tpm2-util.c#L3465-L3518
    command = (0x17F).to_bytes(4, "big")
    selection = bytes.fromhex("00000001 000b 03 800800")
    return hashlib.sha256(bytes(32) + command + selection + composite).hexdigest()


def root_configuration(m: dict[str, Any]) -> None:
    """Check the literal ASCII text extracted from the selected UKI profile."""
    fields(m["config"], "cmdline crypttab mapper")
    cmdline, crypttab, mapper = (m["config"][key] for key in ("cmdline", "crypttab", "mapper"))
    require(isinstance(mapper, str) and mapper != "control"
            and re.fullmatch("[A-Za-z0-9_][A-Za-z0-9_-]{0,63}", mapper) is not None, "invalid root mapper")
    for name, value in (("cmdline", cmdline), ("crypttab", crypttab)):
        require(isinstance(value, str) and value.isascii() and len(value) <= 8192,
                "expected bounded ASCII boot configuration")
        require(hashlib.sha256(value.encode("ascii")).hexdigest() == m["inputs"][name],
                "extracted configuration digest mismatch")
    # The x86 kernel's 2048-byte command-line buffer includes the terminating NUL.
    require(len(cmdline) + 1 <= 2048, "command line exceeds x86 byte limit")
    require(re.fullmatch(r"[ -~]+", cmdline) is not None and
            re.fullmatch(r"[\t\n -~]+", crypttab) is not None, "unsupported boot configuration syntax")
    uuid = m["volume"]
    rows = [row.split() for row in crypttab.splitlines() if row.strip() and not row.lstrip().startswith("#")]
    require(len(rows) == 1 and len(rows[0]) == 4 and rows[0][:3] == [mapper, f"UUID={uuid}", "none"],
            "expected exactly one matching keyfile-free crypttab row")
    opts = set(names(rows[0][3].split(",")))
    require({"luks", "tpm2-device=auto"} <= opts <=
            {"luks", "tpm2-device=auto", "discard", "no-read-workqueue", "no-write-workqueue"},
            "unsupported crypttab root options")
    # A deliberately narrow grammar for a disposable live-root profile. Unknown
    # switches may alter root selection, add a key or enable an emergency shell.
    allowed = {f"rd.luks.name={uuid}={mapper}", f"root=/dev/mapper/{mapper}",
               "rootflags=subvol=@", "rootfstype=btrfs", "rw", "quiet", "splash"}
    args = names(cmdline.strip().split())
    required = allowed - {"quiet", "splash", "rw", "rootfstype=btrfs"}
    require(set(args) <= allowed and required <= set(args),
            "unsupported or ambiguous live-root command line")


def manifest(m: dict[str, Any]) -> list[str]:
    fields(m, "version backend volume pre_boot challenge issued expires entry selected_profile trial_sha256 inputs "
              "policy owned recovery source_hooks built_hooks capabilities config context enrollment")
    number(m["version"], 1, 1)
    number(m["selected_profile"], 0, 2**32 - 2)  # systemd-stub reserves UINT_MAX for base sections.
    require(m["backend"] in ("limine", "systemd-boot"), "unsupported boot backend")
    require(m["context"] == {"platform": "x86", "firmware": "uefi", "format": "luks2",
                             "managed": [m["backend"]], "root": "live", "loader_transition": "idle",
                             "restore": "idle"}, "unsupported platform, volume or pending boot operation")
    for key in ("volume", "pre_boot"):
        identifier(m[key])
    for key in ("challenge", "trial_sha256"):
        digest(m[key])
    number(m["issued"], 1, 2**53 - 1)
    number(m["expires"], m["issued"] + 1, m["issued"] + 3600)
    require(isinstance(m["entry"], str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._@-]{0,191}", m["entry"])
            is not None, "invalid loader entry")
    fields(m["inputs"], INPUTS)
    for value in m["inputs"].values():
        digest(value)
    root_configuration(m)
    policy = m["policy"]
    fields(policy, "mode secure_boot bank pcr7 pcr11 expected_policy_sha256")
    require(policy["mode"] == "direct-7+11" and policy["secure_boot"] == "enforcing"
            and policy["bank"] == "sha256", "unsupported enrollment policy")
    digest(policy["pcr7"])
    digest(policy["pcr11"])
    require(policy["expected_policy_sha256"] == direct_policy_digest(policy["pcr7"], policy["pcr11"]),
            "planned policy digest differs from PCR 7 and PCR 11 measurements")
    owned = m["owned"]
    fields(owned, "token slot token_sha256 slot_sha256")
    number(owned["token"], 0, 31)
    number(owned["slot"], 0, 31)
    digest(owned["token_sha256"])
    digest(owned["slot_sha256"])
    token = m["enrollment"]
    fields(token, "type keyslots tpm2-pcr-bank tpm2-pcrs tpm2-policy-hash before_tokens before_slots")
    require(token["type"] == "systemd-tpm2" and token["keyslots"] == [str(owned["slot"])]
            and token["tpm2-pcr-bank"] == policy["bank"] and token["tpm2-pcrs"] == [7, 11]
            and all(type(pcr) is int for pcr in token["tpm2-pcrs"])
            and token["tpm2-policy-hash"] == policy["expected_policy_sha256"],
            "observed enrollment differs from authorized policy or slot")
    indices = {str(i) for i in range(32)}
    for key, index in (("before_slots", owned["slot"]), ("before_tokens", owned["token"])):
        previous = set(names(token[key]))
        require(previous <= indices and str(index) not in previous, "enrollment ID was not newly allocated")
    rec = m["recovery"]
    fields(rec, "kind slot slot_sha256 image_sha256 entry credential_tested boot_tested")
    number(rec["slot"], 0, 31)
    require(str(rec["slot"]) in token["before_slots"], "recovery slot must predate enrollment")
    digest(rec["slot_sha256"])
    digest(rec["image_sha256"])
    require(rec["kind"] in ("passphrase", "recovery-key") and rec["credential_tested"] is True
            and rec["boot_tested"] is True, "independent recovery must be exercised")
    require(isinstance(rec["entry"], str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._@-]{0,191}", rec["entry"])
            is not None and rec["entry"].casefold() != m["entry"].casefold()
            and rec["slot"] != owned["slot"] and rec["image_sha256"] != m["trial_sha256"],
            "recovery must have an independent entry, image and credential")
    mapped = map_hooks(m["source_hooks"])
    require(m["built_hooks"] == mapped, "built hook order differs from migration plan")
    caps = set(names(m["capabilities"]))
    require(caps == REQUIRED_CAPS, "missing or unsupported image capabilities")
    return mapped


def verify_trial(m: dict[str, Any], state: dict[str, Any], receipt: dict[str, Any], now: int) -> None:
    manifest(m)
    fields(state, "phase manifest_sha256 receipt_sha256 current_boot inputs recovery "
                  "spent_boots spent_challenges spent_images")
    require(state["phase"] == "armed" and state["manifest_sha256"] == fingerprint(m),
            "trial is not the armed manifest")
    require(state["receipt_sha256"] == fingerprint(receipt), "receipt differs from trusted collector output")
    require(m["inputs"] == state["inputs"] and fingerprint(m["recovery"]) == fingerprint(state["recovery"]),
            "boot inputs or recovery inventory drifted")
    fields(receipt, "version boot challenge entry selected_profile trial_sha256 volume captured phase source "
                    "policy token slot token_sha256 slot_sha256 events")
    number(receipt["version"], 1, 1)
    require(type(receipt["selected_profile"]) is int and receipt["selected_profile"] == m["selected_profile"],
            "observed UKI profile differs from armed profile")
    number(receipt["captured"], m["issued"] + 1, m["expires"])
    require(receipt["captured"] <= now <= m["expires"], "stale or future evidence")
    for key in ("challenge", "entry", "trial_sha256", "volume", "policy"):
        require(receipt[key] == m[key], "observed boot differs from armed trial")
    for key in ("token", "slot"):
        number(receipt[key], 0, 31)
    for key, value in m["owned"].items():
        require(receipt[key] == value, "observed token identity differs from enrollment")
    identifier(receipt["boot"])
    require(receipt["boot"] == state["current_boot"] and receipt["boot"] != m["pre_boot"],
            "expected a fresh current boot")
    for history, value in (("spent_boots", receipt["boot"]), ("spent_challenges", m["challenge"]),
                           ("spent_images", m["trial_sha256"])):
        used = names(state[history])
        for item in used:
            if history == "spent_boots":
                identifier(item)
            else:
                digest(item)
        require(value not in used, "replayed boot, challenge or image")
    require(receipt["phase"] == "initrd" and receipt["source"] == "root-activation-v1",
            "missing initrd activation provenance")
    require(receipt["events"] == ["root-closed", "exclusive-systemd-tpm2-attempt",
                                  "owned-slot-activated-root", "mounted-same-live-root"],
            "unproven root activation or extra unlock path recorded")


def cleanup_status(m: dict[str, Any], inventory: dict[str, Any]) -> str:
    """Classify a durable rollback checkpoint. Emits no removal commands."""
    manifest(m)
    fields(inventory, "manifest_sha256 volume phase recovery tokens slots")
    require(inventory["manifest_sha256"] == fingerprint(m) and inventory["volume"] == m["volume"]
            and fingerprint(inventory["recovery"]) == fingerprint(m["recovery"]), "rollback context changed")
    phase = inventory["phase"]
    require(phase in ("fallback-confirmed", "unlink-intent", "erase-slot-intent", "removed"),
            "restore and boot the independent fallback first")
    tokens, slots = inventory["tokens"], inventory["slots"]
    require(isinstance(tokens, dict) and isinstance(slots, dict), "invalid LUKS inventory")
    for index in (*tokens, *slots):
        require(isinstance(index, str) and index in {str(i) for i in range(32)}, "invalid LUKS index")
    for slot_hash in slots.values():
        digest(slot_hash)
    owned = m["owned"]
    tid, sid = str(owned["token"]), str(owned["slot"])
    recovery = m["recovery"]
    require(slots.get(str(recovery["slot"])) == recovery["slot_sha256"], "recovery slot lost or replaced")
    for index, token in tokens.items():
        fields(token, "type sha256 slots")
        require(isinstance(token["type"], str) and bool(token["type"]), "invalid token type")
        digest(token["sha256"])
        refs = names(token["slots"])
        require(all(ref in slots for ref in refs), "dangling token reference")
        if index == tid:
            require(token["type"] == "systemd-tpm2" and token["sha256"] == owned["token_sha256"]
                    and refs == [sid], "token ID was reused or changed")
        else:
            require(sid not in refs, "another token references the owned slot")
    if sid in slots:
        require(slots[sid] == owned["slot_sha256"], "slot ID was reused or changed")
    if tid in tokens:
        require(phase in ("fallback-confirmed", "unlink-intent"), "token reappeared after unlink")
        return "owned token and slot present"
    if sid in slots:
        require(phase in ("unlink-intent", "erase-slot-intent"), "unexpected unlinked slot")
        return "owned slot remains after unlink"
    require(phase in ("erase-slot-intent", "removed"), "unexplained disappearance")
    return "cleanup already satisfied"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action, records in (("plan", ["manifest"]), ("trial", ["manifest", "state", "receipt"]),
                            ("rollback", ["manifest", "inventory"])):
        command = commands.add_parser(action)
        for record in records:
            command.add_argument(record, type=Path)
        if action == "trial":
            command.add_argument("image", type=Path, help="offline copy of the selected trial UKI")
    args = parser.parse_args()
    try:
        m = read_record(args.manifest)
        if args.action == "plan":
            print(" ".join(manifest(m)))
        elif args.action == "trial":
            verify_trial(m, read_record(args.state), read_record(args.receipt), int(time.time()))
            with args.image.open("rb") as stream:
                require(hashlib.file_digest(stream, "sha256").hexdigest() == m["trial_sha256"],
                        "trial image bytes differ from manifest")
            require(int(time.time()) <= m["expires"], "stale or future evidence")
            print("offline trial records consistent")
        else:
            print(cleanup_status(m, read_record(args.inventory)))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"rejected: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
