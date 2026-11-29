"""Compare a systemd-pcrlock JSON log and a simple SHA-256 PCR 7 policy offline."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
from typing import TypedDict


LOG_LIMIT = 16 * 1024 * 1024
POLICY_LIMIT = 4096
ZERO = bytes(32)


class AuditResult(TypedDict):
    extended_event_count: int
    replay_matches_observed: bool
    observed_policy_matches_expected: bool
    historical_policy_matches_expected: bool
    any_prefix_policy_matches_expected: bool


class InvalidRecord(ValueError):
    """A diagnostic safe to print without disclosing input values."""


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    record: dict[str, object] = {}
    for key, value in pairs:
        if key in record:
            raise InvalidRecord("duplicate JSON key")
        record[key] = value
    return record


def reject_constant(_: str) -> object:
    raise InvalidRecord("invalid JSON number")


def read_record(path: Path, limit: int) -> object:
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise InvalidRecord("input exceeds size limit")
    try:
        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
    except InvalidRecord:
        raise
    except (ValueError, RecursionError) as exc:
        raise InvalidRecord("expected a single UTF-8 JSON document") from exc


def digest(value: object) -> bytes:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", value):
        raise InvalidRecord("expected a 64-digit SHA-256 value")
    return bytes.fromhex(value)


def policy_pcr7(value: bytes) -> bytes:
    # TPM_CC_PolicyPCR, TPML_PCR_SELECTION count, TPM_ALG_SHA256, sizeofSelect, pcrSelect
    command = struct.pack(">IIHB3s", 0x17F, 1, 0xB, 3, b"\x80\x00\x00")
    return hashlib.sha256(ZERO + command + hashlib.sha256(value).digest()).digest()


def pcr_index(value: object) -> int:
    if type(value) is not int or not 0 <= value < 24:
        raise InvalidRecord("expected an integer PCR index from 0 to 23")
    return value


def audit(log: object, policy: object) -> AuditResult:
    fields = {"mode", "bank", "pcrs", "historical_pcr7", "expected_policy_digest"}
    if not isinstance(policy, dict) or set(policy) != fields:
        raise InvalidRecord("expected the simple policy record fields")
    if policy["mode"] != "simple-policy-pcr" or policy["bank"] != "sha256":
        raise InvalidRecord("unsupported policy mode or bank")
    selection = policy["pcrs"]
    if (
        not isinstance(selection, list)
        or len(selection) != 1
        or pcr_index(selection[0]) != 7
    ):
        raise InvalidRecord("only PCR 7 is supported")
    expected = digest(policy["expected_policy_digest"])
    historical = digest(policy["historical_pcr7"])

    if (
        not isinstance(log, dict)
        or not isinstance(log.get("pcrs"), list)
        or not isinstance(log.get("log"), list)
    ):
        raise InvalidRecord("expected systemd-pcrlock log and pcrs arrays")
    observed: bytes | None = None
    seen: set[int] = set()
    for row in log["pcrs"]:
        if not isinstance(row, dict):
            raise InvalidRecord("expected PCR summary object")
        index = pcr_index(row.get("pcr"))
        if index in seen:
            raise InvalidRecord("duplicate PCR summary")
        seen.add(index)
        if index == 7:
            observed = digest(row.get("observedSHA256"))
    if observed is None:
        raise InvalidRecord("missing observed PCR 7")

    value = ZERO
    prefix_matches = policy_pcr7(value) == expected
    count = 0
    for row in log["log"]:
        if not isinstance(row, dict):
            raise InvalidRecord("expected event object")
        index = pcr_index(row.get("pcr"))
        if index != 7:
            continue
        event = row.get("event")
        if isinstance(event, str) and event.strip():
            no_action = event.strip().lower().replace("_", "-") in {"no-action", "ev-no-action"}
        elif type(event) is int and 0 <= event <= 0xFFFFFFFF:
            no_action = event == 3
        else:
            raise InvalidRecord("expected an event name or unsigned 32-bit event type for PCR 7")
        # TCG EV_NO_ACTION is informational, even if the record includes a digest.
        if no_action:
            continue
        if "sha256" not in row:
            raise InvalidRecord("missing SHA-256 digest for PCR 7 extension")
        event_digest = digest(row["sha256"])
        value = hashlib.sha256(value + event_digest).digest()
        count += 1
        prefix_matches |= policy_pcr7(value) == expected

    return AuditResult(
        extended_event_count=count,
        replay_matches_observed=value == observed,
        observed_policy_matches_expected=policy_pcr7(observed) == expected,
        historical_policy_matches_expected=policy_pcr7(historical) == expected,
        any_prefix_policy_matches_expected=prefix_matches,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "log", type=Path, help="single systemd-pcrlock log JSON document"
    )
    parser.add_argument("policy", type=Path, help="local JSON policy record")
    args = parser.parse_args()
    try:
        result = audit(
            read_record(args.log, LOG_LIMIT), read_record(args.policy, POLICY_LIMIT)
        )
    except InvalidRecord as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    except OSError:
        print("Unable to read input file", file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
