#!/usr/bin/env python3
"""Configure a verified unsigned artifact locally without modifying its executable."""
import copy, pathlib, plistlib, re, sys, urllib.parse, zipfile

src, dst, endpoint_file = map(pathlib.Path, sys.argv[1:])
assert src.resolve() != dst.resolve() and not dst.exists()
endpoint = endpoint_file.read_text(encoding="utf-8-sig").strip()
url = urllib.parse.urlsplit(endpoint)
assert url.scheme == "https" and url.hostname and url.hostname != "localhost.invalid"
assert url.username is None and url.password is None and not url.query and not url.fragment
assert url.path in ("", "/") and not re.search(r"[\x00-\x20\\]", endpoint)
endpoint = endpoint.rstrip("/")
name = "Payload/Koshelek.app/Info.plist"
widget = "Payload/Koshelek.app/PlugIns/KoshelekWidget.appex/Info.plist"
with zipfile.ZipFile(src) as old:
    assert old.testzip() is None
    names = old.namelist()
    assert len(set(names)) == len(names)
    assert all(n.startswith("Payload/") and ".." not in pathlib.PurePosixPath(n).parts for n in names)
    assert all("_CodeSignature" not in n and not n.endswith("embedded.mobileprovision") for n in names)
    p = plistlib.loads(old.read(name))
    assert p["CFBundleIdentifier"] == "ru.koshelek.app.voicecard" and p["CFBundleVersion"] == "5"
    assert p["KopilkaServerURL"] == "https://localhost.invalid"
    assert plistlib.loads(old.read(widget))["CFBundleIdentifier"] == "ru.koshelek.app.voicecard.widget"
    p["KopilkaServerURL"] = endpoint
    with zipfile.ZipFile(dst, "x") as new:
        for entry in old.infolist():
            data = plistlib.dumps(p, fmt=plistlib.FMT_BINARY) if entry.filename == name else old.read(entry)
            new.writestr(copy.copy(entry), data)
    with zipfile.ZipFile(dst) as new:
        assert new.testzip() is None and new.namelist() == names
        assert plistlib.loads(new.read(name)) == p
        assert all(new.read(n) == old.read(n) for n in names if n != name)
print("Local unsigned IPA verified; only main Info.plist changed.")
