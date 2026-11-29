"""Synthetic records for the offline PCR 7 comparison."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from typing import Any

from tools import pcr_policy_audit as audit


# Independently calculated with .NET SHA256 and literal big-endian command bytes
# 00 00 01 7f 00 00 00 01 00 0b 03 80 00 00. The event digests are byte ranges.
INITIAL = "00" * 32
INITIAL_POLICY = "8b5682d81b29435d08d79278150611dc7e5923b2fefcce684a09577b40130a8b"
FIRST = "bb2275c49f28ad52cae6d55e34a974a58c7a3ba26f976e8ecbbe7a536918dc73"
FIRST_POLICY = "fcdeb7dd75c4cf81c0bb19f1c6fcd1f1585401c9b49141de6a425ba1d2d29475"
FINAL = "78a33bb1b54939008f84a36c9f49f5684364138f9195c8d42fe4592d0f417f9d"
FINAL_POLICY = "f07003b27808b737c8b2d552fbb1e9ae3d9a602562bba4cb434336bb3c93f266"


def policy() -> dict[str, Any]:
    return {
        "mode": "simple-policy-pcr",
        "bank": "sha256",
        "pcrs": [7],
        "historical_pcr7": FIRST,
        "expected_policy_digest": FIRST_POLICY,
    }


def log() -> dict[str, Any]:
    return {
        "log": [
            {
                "pcr": 7,
                "event": "efi-variable-driver-config",
                "sha256": bytes(range(32)).hex(),
            },
            {"pcr": 4, "event": "efi-action", "sha256": "fe" * 32},
            {"pcr": 7, "event": "no-action", "sha256": "ff" * 32},
            {"pcr": 7, "event": "separator", "sha256": bytes(range(32, 64)).hex()},
        ],
        "pcrs": [{"pcr": 7, "observedSHA256": FINAL}],
    }


class ReplayTests(unittest.TestCase):
    def test_known_policy_vectors(self) -> None:
        for value, expected in (
            (INITIAL, INITIAL_POLICY),
            (FIRST, FIRST_POLICY),
            (FINAL, FINAL_POLICY),
        ):
            with self.subTest(value=value):
                self.assertEqual(
                    audit.policy_pcr7(bytes.fromhex(value)).hex(), expected
                )

    def test_historical_matches_intermediate_prefix(self) -> None:
        self.assertEqual(
            audit.audit(log(), policy()),
            {
                "extended_event_count": 2,
                "replay_matches_observed": True,
                "observed_policy_matches_expected": False,
                "historical_policy_matches_expected": True,
                "any_prefix_policy_matches_expected": True,
            },
        )

    def test_observation_independent_of_replay_and_reported_flag(self) -> None:
        data = log()
        data["log"].reverse()
        data["pcrs"][0]["hashMatchesEventLog"] = True
        result = audit.audit(data, policy() | {"expected_policy_digest": FINAL_POLICY})
        self.assertFalse(result["replay_matches_observed"])
        self.assertTrue(result["observed_policy_matches_expected"])
        self.assertFalse(result["any_prefix_policy_matches_expected"])
        self.assertFalse(result["historical_policy_matches_expected"])

    def test_initial_prefix_and_no_action_without_digest(self) -> None:
        data = {
            "log": [{"pcr": 7, "event": "EV_NO_ACTION"}],
            "pcrs": [{"pcr": 7, "observedSHA256": INITIAL}],
        }
        result = audit.audit(
            data, policy() | {"expected_policy_digest": INITIAL_POLICY}
        )
        self.assertEqual(result["extended_event_count"], 0)
        self.assertTrue(result["any_prefix_policy_matches_expected"])
        self.assertTrue(result["replay_matches_observed"])

    def test_numeric_events_and_null_unrelated_fields(self) -> None:
        for event in (0, 0xFFFFFFFF):
            with self.subTest(event=event):
                data = log()
                data["log"][0]["event"] = event
                data["log"][1:3] = [
                    {"pcr": 4, "event": None, "sha256": "fe" * 32},
                    {"pcr": 4, "event": "efi-action", "sha256": None},
                    {"pcr": 4, "event": False, "sha256": False},
                ]
                self.assertEqual(audit.audit(data, policy()), audit.audit(log(), policy()))

    def test_no_action_discriminators_ignore_unused_digests(self) -> None:
        for event in (3, "no-action", " EV_NO_ACTION "):
            with self.subTest(event=event):
                data = log()
                data["log"][2] = {"pcr": 7, "event": event, "sha256": None}
                self.assertEqual(audit.audit(data, policy()), audit.audit(log(), policy()))

    def test_final_observed_value_is_also_a_prefix(self) -> None:
        result = audit.audit(log(), policy() | {"expected_policy_digest": FINAL_POLICY})
        self.assertTrue(result["observed_policy_matches_expected"])
        self.assertTrue(result["any_prefix_policy_matches_expected"])
        self.assertFalse(result["historical_policy_matches_expected"])

    def test_historical_match_absent_from_current_boot(self) -> None:
        data = log()
        data["log"].pop()
        data["pcrs"][0]["observedSHA256"] = FIRST
        result = audit.audit(
            data,
            policy()
            | {"historical_pcr7": FINAL, "expected_policy_digest": FINAL_POLICY},
        )
        self.assertTrue(result["replay_matches_observed"])
        self.assertTrue(result["historical_policy_matches_expected"])
        self.assertFalse(result["observed_policy_matches_expected"])
        self.assertFalse(result["any_prefix_policy_matches_expected"])

    def test_selection_is_explicit_and_exclusive(self) -> None:
        for change in (
            {"mode": "signed"},
            {"bank": "sha1"},
            {"pcrs": [7, 11]},
            {"pcrs": [True]},
            {"pcrs": [7.0]},
            {"pcrs": "7"},
            {"pin": True},
            {"pcrs": []},
        ):
            with self.subTest(change=change), self.assertRaises(audit.InvalidRecord):
                audit.audit(log(), policy() | change)

    def test_digests(self) -> None:
        for field in ("historical_pcr7", "expected_policy_digest"):
            for invalid in (None, False, "0" * 63, "gg" * 32, "00 " * 32):
                with (
                    self.subTest(field=field, invalid=invalid),
                    self.assertRaises(audit.InvalidRecord),
                ):
                    audit.audit(log(), policy() | {field: invalid})

    def test_malformed_event_rows(self) -> None:
        for row in (
            [],
            {},
            {"pcr": 7, "event": "separator"},
            {"pcr": True, "event": "separator"},
            {"pcr": 24, "event": "separator"},
            {"pcr": -1, "event": "separator"},
            {"pcr": 7, "sha256": "00" * 32},
            {"pcr": 7, "event": "separator", "sha256": None},
            {"pcr": 7, "event": "separator", "sha256": "12"},
            *(
                {"pcr": 7, "event": event, "sha256": "00" * 32}
                for event in (None, True, False, -1, 2**32, 3.0, " ", [], {})
            ),
        ):
            with self.subTest(row=row), self.assertRaises(audit.InvalidRecord):
                audit.audit(log() | {"log": [row]}, policy())

    def test_invalid_summary_and_log_shape(self) -> None:
        row = log()["pcrs"][0]
        for change in (
            {"pcrs": []},
            {"pcrs": [row, row]},
            {"pcrs": [None]},
            {"pcrs": "7"},
            {"pcrs": [row | {"pcr": False}]},
            {"pcrs": [row | {"observedSHA256": ""}]},
            {"log": {}},
            {"log": None},
        ):
            with self.subTest(change=change), self.assertRaises(audit.InvalidRecord):
                audit.audit(log() | change, policy())


class InputTests(unittest.TestCase):
    def test_rejects_combined_exports_duplicates_and_invalid_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "log.json"
            for raw in (b"{}\n{}", b"{", b"\xff", b'{"x":{"pcr":7,"pcr":8}}', b"[NaN]"):
                path.write_bytes(raw)
                with self.subTest(raw=raw), self.assertRaises(audit.InvalidRecord):
                    audit.read_record(path, audit.LOG_LIMIT)

    def test_size_limit_in_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "policy.json"
            path.write_bytes(b"{}" + b" " * (audit.POLICY_LIMIT - 2))
            self.assertEqual(audit.read_record(path, audit.POLICY_LIMIT), {})
            with path.open("ab") as stream:
                stream.write(b" ")
            with self.assertRaises(audit.InvalidRecord):
                audit.read_record(path, audit.POLICY_LIMIT)

    def test_cli_outputs_only_comparisons_and_redacts_errors(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            events, record = (
                Path(directory) / name for name in ("events.json", "policy.json")
            )
            events.write_text(json.dumps(log()), encoding="utf-8")
            record.write_text(json.dumps(policy()), encoding="utf-8")
            command = [sys.executable, "-B", audit.__file__, str(events), str(record)]
            ok = subprocess.run(
                command, capture_output=True, text=True, timeout=10, check=True
            )
            self.assertEqual(json.loads(ok.stdout), audit.audit(log(), policy()))
            self.assertEqual(ok.stderr, "")
            record.write_text(
                '{"secret-identifier":1,"secret-identifier":2}', encoding="utf-8"
            )
            bad = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(bad.stdout, "")
            self.assertNotIn("secret-identifier", bad.stderr)
            self.assertNotIn("Traceback", bad.stderr)
