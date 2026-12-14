# Local builds

Use Python 3.12+ and Java 25. On Windows, the build can fetch the pinned
OxygenOS inputs and required tools; on other systems provide Android NDK r29.

For a local build with the existing signing certificate, create
`.keys/local-build.json` (ignored by Git). Example with placeholder paths:

```json
{
  "signing_key": ".keys/opcamera.p12",
  "signing_password_file": ".keys/password.txt",
  "signing_alias": "opcamera"
}
```

Keep the key and password file private. The profile stores paths, not secrets.
Run `python -m scripts.build_local --online` to populate caches or
`python -m scripts.build_local` to build offline from verified cached inputs.
Optional profile fields: `jdk`, `jadx`, `sdk`, `ndk`, `erofs`, `stock`, `cache`.
Use `--output` to select an unused ZIP path. Do not overwrite a published asset.

GitHub Actions uses Ubuntu 26.04 with Java 25 and the pinned Android NDK
r29. Local Windows builds remain supported. Native output hashes are
checked against the same reference on either host.

The verified Linux metadata ELF is converted to the exact original reference
by restoring only its compiler comment and GNU build ID metadata. Both the
Linux preimage and canonical output must match their pinned whole-file hashes;
APK entry hashes and signing requirements are unchanged.
