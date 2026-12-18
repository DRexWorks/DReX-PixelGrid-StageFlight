# Security policy

## Report a vulnerability privately

Use [Report a vulnerability](https://github.com/DRexWorks/DReX-PixelGrid-StageFlight/security/advisories/new) on GitHub. Keep sensitive details out of public issues and pull requests.

Please include the release tag or commit, the affected component, your operating system and relevant OBS or Blender versions. Describe the impact and the smallest steps that reproduce the problem using synthetic data. Redact stream keys, tokens, private addresses and personal paths. Avoid attaching a full OBS profile or production show file.

If a credential has been exposed, revoke or rotate it with its provider immediately. Report where it appeared without including the credential itself.

## Safer setup

- Download builds from [this repository's releases](https://github.com/DRexWorks/DReX-PixelGrid-StageFlight/releases). Before installing, compare the Windows ZIP's SHA-256 hash with the matching `.sha256` file. In PowerShell, use `Get-FileHash -Algorithm SHA256 -LiteralPath .\your-download.zip`. A matching hash checks the file against the published digest. It cannot independently identify the publisher.
- For a single computer, keep Art-Net bound to `127.0.0.1`. For separate computers, use a trusted show network, bind to the intended interface and limit inbound UDP traffic to the expected sender and port. The StageFlight receiver does not authenticate Art-Net packets. Keep the input ports off the public internet.
- Test changes with a local scene before going live. Use a separate OBS source and port for each sender to keep lighting controls and drone motion separate.
