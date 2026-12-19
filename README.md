# Voice confirmation candidate — reproducible transfer

This is a build-only recipe for an unsigned, separately installed iOS candidate. It contains only the approved voice changes and a manifest for 174 already-public iOS blobs from the single pinned upstream commit. It never clones upstream history or retrieves Android assets or other private material.

The public runner configures an inert `https://localhost.invalid` endpoint. The workflow starts on initial publication and supports manual dispatch and has no secrets, release upload, or real endpoint. Add only an expiring RSA-3072 public X.509 recipient certificate at `recipient.pem`; keep its private counterpart somewhere not accessible to GitHub. Output contains only authenticated encrypted CMS bytes and their checksum, expires after one day, and is not an installable IPA.

After authorized decryption, run `python3 package-local.py placeholder.ipa configured.ipa endpoint.txt` on a private machine. The endpoint stays local. The script asserts the separate bundle identities and that only the main Info.plist changes. Signing and an actual iPhone mic/device test are separate.
