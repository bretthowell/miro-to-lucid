# Release Signing And Verification

The release archives are ordinary `.zip` files with a byte-identical `.skill` alias. Signing is detached: it does not change the archives and does not affect installation in Claude Desktop, Claude Code, or normal unzip tooling.

`make package-skill` always writes a timestamped checksum manifest:

```bash
dist/miro-to-lucid-<version>.SHA256SUMS
```

For full release distribution, maintainers may sign that manifest with an encrypted private key kept outside this repository.

## Create a release key

Do this once on a trusted machine. Keep the private key offline or in a password manager. Commit only the public key if you want users and agents to verify releases without asking you for it. If `release/signing-public.pem` is tracked, the release workflow will attach it to GitHub Releases as a verification asset.

```bash
mkdir -p ~/.miro-to-lucid-signing
chmod 700 ~/.miro-to-lucid-signing
openssl genrsa -aes256 -out ~/.miro-to-lucid-signing/miro-to-lucid-release-private.pem 3072
chmod 600 ~/.miro-to-lucid-signing/miro-to-lucid-release-private.pem
mkdir -p release
openssl rsa -in ~/.miro-to-lucid-signing/miro-to-lucid-release-private.pem -pubout -out release/signing-public.pem
```

OpenSSL will prompt for the private-key passphrase. Do not store that passphrase in the repository, shell history, CI variables, or `.env`.

Record the public key fingerprint in release notes or another stable public location after the key is created:

```bash
shasum -a 256 release/signing-public.pem
```

The public key may be distributed with release assets, but the fingerprint is the out-of-band anchor reviewers can compare against if the release page itself is ever in doubt.

The current release-signing public key fingerprint is:

```text
8d0046f1d1caa34c5d61a24ae3b8959ef098b8f4bc668b22a0d67a62ef95ac1c  release/signing-public.pem
```

## Build and sign

```bash
make package-skill-signed SIGNING_PRIVATE_KEY=~/.miro-to-lucid-signing/miro-to-lucid-release-private.pem
```

If `release/signing-public.pem` exists, the signing script verifies the signature immediately after writing it.

## Verify a release

From a directory containing the release archives, checksum manifest, signature, and public key:

```bash
openssl dgst -sha256 -verify signing-public.pem \
  -signature miro-to-lucid-<version>.SHA256SUMS.sig \
  miro-to-lucid-<version>.SHA256SUMS

shasum -a 256 -c miro-to-lucid-<version>.SHA256SUMS
```

The first command proves the checksum manifest was signed by the release private key. The second proves the downloaded `.zip` and `.skill` match that signed manifest.

CI verifies that the generated archives match the generated manifest. Signature verification is intentionally maintainer-side or user-side because the private signing key is not stored in CI.

## Rotation and revocation

If the private key may have been exposed, stop using it immediately, remove the corresponding public key from future releases, and publish a release note identifying the last release signed with the old key. Generate a new encrypted private key, commit the new public key, and publish the new public key fingerprint before using it for a release.

Existing signatures remain historical integrity records for the key that signed them. They should not be treated as trustworthy after a key compromise unless the organization has independently preserved and trusted the relevant release artifacts.

## Scope

This is integrity verification, not platform code signing, notarization, entitlement enforcement, or an installer gate. Users can still install and inspect the archive without verifying it, but verification gives security reviewers and trusted agents a deterministic way to detect a modified release artifact.

The signing commands are expected to work with OpenSSL 3.x. macOS LibreSSL 3.x is also expected to work for these commands, but maintainers should test the signing and verification flow on the machine used for release.
