#!/usr/bin/env bash
set -euo pipefail
umask 077
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d "$RUNNER_TEMP/kopilka-voice.XXXXXXXX")"
trap 'rm -rf -- "$work"' EXIT
out="$RUNNER_TEMP/voice-transfer"
mkdir "$out"
python3 "$here/fetch-ios.py" "$work/src"
cd "$work/src"
for change in voice-base voice-parser voice-card; do
  git apply --check "$here/patches/$change.patch"
  git apply "$here/patches/$change.patch"
done
python3 "$here/test-voice-card.py"
python3 "$here/isolate.py" "$work/src"

cd "$work"
curl --disable -fsSL --retry 2 --proto '=https' --proto-redir '=https' \
  https://github.com/yonaskolb/XcodeGen/releases/download/2.49.1/xcodegen.zip -o xcodegen.zip
echo '85a9fc411a8d0c1679093b9cd56f6cc4d6b360758eb8a0819cc730e10730f63b  xcodegen.zip' | shasum -a 256 -c -
ditto -x -k xcodegen.zip xcg
chmod u+x xcg/xcodegen/bin/xcodegen
cd "$work/src"
"$work/xcg/xcodegen/bin/xcodegen" generate
xcodebuild -version
if ! xcodebuild -project Koshelek.xcodeproj -scheme Koshelek -configuration Release \
  -sdk iphoneos -destination 'generic/platform=iOS' -derivedDataPath "$work/build" \
  ARCHS=arm64 ONLY_ACTIVE_ARCH=NO CURRENT_PROJECT_VERSION=5 \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY= \
  build > "$work/xcodebuild.log" 2>&1; then
  grep -E 'error:|BUILD FAILED' "$work/xcodebuild.log" | tail -35 >&2
  exit 1
fi
app="$work/build/Build/Products/Release-iphoneos/Koshelek.app"
widget="$app/PlugIns/KoshelekWidget.appex"
for binary in "$app/Koshelek" "$widget/KoshelekWidget"; do
  [[ "$(lipo -archs "$binary")" == arm64 ]]
  if otool -l "$binary" | grep 'LC_CODE_SIGNATURE' > /dev/null; then
    echo "Unexpected code signature"; exit 1
  fi
done
[[ -z "$(find "$app" \( -name embedded.mobileprovision -o -name _CodeSignature \) -print -quit)" ]]
python3 - "$app" "$widget" <<'PY'
import pathlib, plistlib, sys
app, widget = map(pathlib.Path, sys.argv[1:])
for path, identifier, binary in [(app, "ru.koshelek.app.voicecard", "Koshelek"),
                                  (widget, "ru.koshelek.app.voicecard.widget", "KoshelekWidget")]:
    p = plistlib.loads((path / "Info.plist").read_bytes())
    assert p["CFBundleIdentifier"] == identifier
    assert p["CFBundleExecutable"] == binary
    assert p["CFBundleVersion"] == "5"
    assert sorted(p["UIDeviceFamily"]) == [1, 2]
    machine = (path / binary).read_bytes()
    assert b"sslip.io" not in machine and b"nip.io" not in machine
p = plistlib.loads((app / "Info.plist").read_bytes())
assert p["KopilkaServerURL"] == "https://localhost.invalid"
assert any("koshelek-voicecard" in x.get("CFBundleURLSchemes", []) for x in p["CFBundleURLTypes"])
PY
mkdir "$work/Payload"
ditto "$app" "$work/Payload/Koshelek.app"
(cd "$work"; zip -qry placeholder.ipa Payload)
unzip -tq "$work/placeholder.ipa"

openssl3="$(brew --prefix openssl@3)/bin/openssl"
[[ "$("$openssl3" version)" == "OpenSSL 3."* ]]
[[ "$(grep -c '^-----BEGIN CERTIFICATE-----$' "$here/recipient.pem")" == 1 ]]
[[ "$(grep -c '^-----END CERTIFICATE-----$' "$here/recipient.pem")" == 1 ]]
if grep -q 'PRIVATE KEY' "$here/recipient.pem"; then exit 1; fi
"$openssl3" x509 -in "$here/recipient.pem" -noout -checkend 60
"$openssl3" x509 -in "$here/recipient.pem" -noout -text | grep 'Public-Key: (3072 bit)' >/dev/null
"$openssl3" cms -encrypt -binary -aes-256-gcm -in "$work/placeholder.ipa" \
  -outform DER -out "$out/placeholder.ipa.cms" -recip "$here/recipient.pem" \
  -keyopt rsa_padding_mode:oaep -keyopt rsa_oaep_md:sha256
"$openssl3" cms -cmsout -inform DER -in "$out/placeholder.ipa.cms" -out /dev/null
[[ -s "$out/placeholder.ipa.cms" ]]
(cd "$out"; shasum -a 256 placeholder.ipa.cms > SHA256SUMS)
rm -- "$work/placeholder.ipa"
echo "Verified unsigned arm64 build 5 and encrypted transfer; no clear IPA uploaded."
