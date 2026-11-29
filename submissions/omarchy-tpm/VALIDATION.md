# Validating the TPM migration proposal

The 46 offline tests passed on Windows with Python 3.13.6 and 3.14.2, and on Linux with Python 3.13.18 in a container with no network, a read-only root filesystem and read-only source mounts. This verifies record parsing and decision logic. TPM activation, Secure Boot enforcement, recovery boots, snapshot/restore integration and the proposed initrd collector remain untested. All four GitHub CI jobs passed the 46-test suite on Ubuntu and Windows with Python 3.13 and 3.14. [GitHub Actions run](https://github.com/avanishkasar/omarchy-upstream-investigation/actions/runs/46269594087)

Run the offline validator tests from the repository root with Python 3.13 or 3.14.

```powershell
python -B -m unittest discover -s tests -p test_tpm_migration.py -v
```

The validator checks the proposed manifest, trial receipt, image bytes and rollback inventory. Its trust assumptions and input formats are in the [offline validator contract](PROPOSAL.md#offline-validator-contract). The proposed boot, snapshot, restore and recovery trials remain pending. [VM acceptance cases](PROPOSAL.md#vm-acceptance-before-integration)

For the historical single-PCR enrollment, the separate [PCR audit](../../docs/TPM_PCR_FINDINGS.md) compares a retained event log and observed PCR with an expected PolicyPCR digest.
