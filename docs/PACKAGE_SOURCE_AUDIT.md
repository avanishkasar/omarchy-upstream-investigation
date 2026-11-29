# Source audit of Omarchy 4.5.0-3 for x86_64

On November 29, 2026, all **555 package-owned files under `/usr/bin`** had the same SHA-256 in the official stable package, the saved installed-file manifest and the raw Git blobs at tag `v4.5.0` (`ac2690cd7be4f47e4a255f5e2e78d904d436b068`). The stable repository database also confirms the downloaded archive’s filename, length of 81,676,447 bytes and SHA-256 of `bfe75d086c8b5c919280372afdd72e8cc7b0f66745f052d826b5a588fdad33eb`. [Official package](https://pkgs.omarchy.org/stable/x86_64/omarchy-4.5.0-3-x86_64.pkg.tar.zst) · [Stable database](https://pkgs.omarchy.org/stable/x86_64/omarchy.db) · [Source tree](https://github.com/omacom/omarchy/tree/ac2690cd7be4f47e4a255f5e2e78d904d436b068/bin)

## Which recipe built release 3?

The official publish log records a successful November 5 build that published `omarchy-4.5.0-3-x86_64` to RC at 03:18:26 UTC. Its `rc_commit` field identifies the packaging revision as `c7a1ef7f86cccab072fb11f22564862c03f50199`. A second record names the same package in the successful RC-to-stable promotion at 04:40:31 UTC. The release workflow records the recipe revision separately from its own tooling commit. [Publish log](https://pkgs.omarchy.org/publish-log.jsonl) · [Build run](https://github.com/omacom/omarchy-pkgs/actions/runs/41959664505) · [Promotion run](https://github.com/omacom/omarchy-pkgs/actions/runs/41969090926) · [Workflow used for this build](https://github.com/omacom/omarchy-pkgs/blob/f7913555f43a3b5cca7953da938894dad258db6d/.github/workflows/release-rc.yml)

The raw `PKGBUILD` at that RC revision hashes to `e18bebad791b79c5a51588a93f6b50a2e81037da9502b6f38eb9336ec083c417`, exactly the `pkgbuild_sha256sum` embedded in the distributed archive. It sets `pkgrel=3` and pins source commit `ac2690cd7be4f47e4a255f5e2e78d904d436b068`. The recipes at `9043460` and `57d73d8` both specify release 2 and pin `a948d8a6871f446b335258c827648ac5f4e9428b`. Their recipe digests differ from the embedded value. [Release-3 recipe](https://github.com/omacom/omarchy-pkgs/blob/c7a1ef7f86cccab072fb11f22564862c03f50199/pkgbuilds/omarchy/PKGBUILD) · [Historical release-2 recipe](https://github.com/omacom/omarchy-pkgs/blob/9043460ca583d8f012c75f2321bfc0f39cb3649e/pkgbuilds/omarchy/PKGBUILD) · [Inspected master recipe](https://github.com/omacom/omarchy-pkgs/blob/57d73d846f8ba83a8c804fdd58a78098c1f39b04/pkgbuilds/omarchy/PKGBUILD)

## File coverage and differences

- **Package versus tag and installation.** Every archive member under `usr/bin/` mapped by basename to one tagged `bin/` blob and one installed checksum. There were zero digest mismatches, missing installed entries, extra installed entries or unmapped package files. The archive’s `.MTREE` also agreed on the size and SHA-256 of all 555 members.
- **Five source-only files.** The tag contains 560 files under `bin/`. The release recipe assigns `omarchy-debug`, `omarchy-debug-idle` and `omarchy-upload-log` to `omarchy-settings`. The revocation hook present in this tag assigns `omarchy-security-functions` and `omarchy-sudo-passwordless` there as well. These five account for the entire inventory difference. [Settings recipe](https://github.com/omacom/omarchy-pkgs/blob/c7a1ef7f86cccab072fb11f22564862c03f50199/pkgbuilds/omarchy-settings/PKGBUILD)
- **Local tag tarball.** All 560 file digests in `tasks/stable-bin.tar` differ from the corresponding raw Git blobs, including all 555 distributed files. For every entry, changing LF to CRLF in the Git blob reproduces the tar member exactly. The audit therefore read the authoritative source bytes with `git ls-tree` and `git cat-file --batch` at the resolved tag. All reported digests use the original bytes of their respective inputs.
- **Updater spot check.** The distributed and tagged `omarchy-update` is 5,534 bytes with SHA-256 `9f7b20581444fb8f8672ff5596bd8ff95f65590f018789a9b49a98ceb4b55985`. The installed manifest records that same digest. The historical source is 5,368 bytes with SHA-256 `9f1318c2ebb40d4357a021a2c041efe3a057c4b4cedd3e9ea2e409806eeebb88`. [Tagged updater](https://github.com/omacom/omarchy/blob/ac2690cd7be4f47e4a255f5e2e78d904d436b068/bin/omarchy-update) · [Historical updater](https://github.com/omacom/omarchy/blob/a948d8a6871f446b335258c827648ac5f4e9428b/bin/omarchy-update)

## Embedded metadata

SHA-256 covers the bytes of each member as stored inside the package, including the gzip encoding of `.MTREE`.

- `.BUILDINFO` (14,903 bytes) — `fb7acb2d60d9881f517e6f7bf4c2e31d63f32c0940c4e9ce60c5661ccdf6cbe2`
- `.PKGINFO` (925 bytes) — `623d828d5d5e054c73a4a092b6819d9f313859d99c99fec536bae8e80712dc10`
- `.MTREE` (83,089 bytes) — `41fb72277fb006e683ecaadc2edc42cda95c3c4822c204f93fd64017b7a43d4d`

The separately retained `omarchy.BUILDINFO` uses CRLF on all 405 lines and has its own digest. The private report at `evidence/private/PACKAGE_SOURCE_AUDIT.json` records both digests, the release records, and the per-file comparisons.

The evidence identifies the declared source revision and verifies the content of every distributed command against it. A full build-source attestation remains outside this audit. Other package paths, build-environment integrity, package-signature verification and reproduction of the complete archive were outside the comparison. The installation evidence is the previously captured checksum manifest.
