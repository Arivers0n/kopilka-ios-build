#!/usr/bin/env python3
"""Fetch only exact pinned public iOS blobs, never a repository archive."""
import concurrent.futures, hashlib, json, pathlib, re, sys, urllib.parse, urllib.request

base = pathlib.Path(__file__).resolve().parent
dst = pathlib.Path(sys.argv[1]).resolve()
doc = json.loads((base / "ios-files.json").read_text())
pin = "cf6394a1ca26d7ad91418e02783f05f269527325"
assert doc["commit"] == pin
entries = doc["files"]
assert len(entries) == 174 and len({row[0] for row in entries}) == 174
assert sum(row[2] for row in entries) == 8590676
assert not dst.exists()
dst.mkdir(parents=True)
origin = "https://raw.githubusercontent.com"
root = origin + "/Arivers0n/MoneyAriverson/" + pin + "/"


def download(row):
    name, sha, length = row
    path = pathlib.PurePosixPath(name)
    assert not path.is_absolute() and ".." not in path.parts and str(path) == name
    assert name == "project.yml" or (
        len(path.parts) >= 2 and path.parts[0] in {"Koshelek", "KoshelekWidget"}
        and path.suffix in {".swift", ".json", ".png", ".wav"}
    )
    assert re.fullmatch(r"[a-f0-9]{40}", sha) and 0 <= length <= 8_000_000
    url = root + urllib.parse.quote(name, safe="/")
    with urllib.request.urlopen(url, timeout=30) as reply:
        assert reply.geturl() == url
        data = reply.read(length + 1)
    assert len(data) == length
    assert hashlib.sha1(("blob %d\0" % length).encode() + data).hexdigest() == sha
    target = dst.joinpath(*path.parts)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as file:
        file.write(data)


with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    list(pool.map(download, entries))

print("Verified 174 public iOS blobs at pinned revision.")
