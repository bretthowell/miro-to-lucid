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
openssl genrsa -aes256 -out ~/.miro-to-lucid-signing/miro-to-lucid-release-private.pem 3072
mkdir -p release
openssl rsa -in ~/.miro-to-lucid-signing/miro-to-lucid-release-private.pem -pubout -out release/signing-public.pem
```

OpenSSL will prompt for the private-key passphrase. Do not store that passphrase in the repository, shell history, CI variables, or `.env`.

## Build and sign

```bash
make package-skill-signed SIGNING_PRIVATE_KEY=~/.miro-to-lucid-signing/miro-to-lucid-release-private.pem
```

If `release/signing-public.pem` exists, the signing script verifies the signature immediately after writing it.

## Verify a release

From a directory containing the release archives, checksum manifest, signature, and public key:

```bash
openssl dgst -sha256 -verify release/signing-public.pem \
  -signature miro-to-lucid-<version>.SHA256SUMS.sig \
  miro-to-lucid-<version>.SHA256SUMS

shasum -a 256 -c miro-to-lucid-<version>.SHA256SUMS
```

The first command proves the checksum manifest was signed by the release private key. The second proves the downloaded `.zip` and `.skill` match that signed manifest.

## Scope

This is integrity verification, not platform code signing, notarization, entitlement enforcement, or an installer gate. Users can still install and inspect the archive without verifying it, but verification gives security reviewers and trusted agents a deterministic way to detect a modified release artifact.
