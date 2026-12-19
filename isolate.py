#!/usr/bin/env python3
"""Erase bundled service routing and isolate the candidate application."""
import pathlib, re, sys
root = pathlib.Path(sys.argv[1]).resolve()
files = [root / "project.yml"] + sorted(root.glob("Koshelek/**/*.swift")) + sorted(root.glob("KoshelekWidget/**/*.swift"))
assert len(files) > 40
count = 0


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


for p in files:
    previous = p.read_text(encoding="utf-8")
    s = re.sub(r"ru\.koshelek\.app(?!\.voicecard)", "ru.koshelek.app.voicecard", previous)
    for old, new in (("koshelek://", "koshelek-voicecard://"),
                     ("Schemes: [koshelek]", "Schemes: [koshelek-voicecard]"),
                     ('callbackURLScheme: "koshelek"', 'callbackURLScheme: "koshelek-voicecard"')):
        s = s.replace(old, new)
    if p.name == "Brain.swift":
        s, n = re.subn(r'(enum ServerDefaults \{\n)    static let url = "https://[^"\n]+"', r'''\1    static let url: String = {
        guard let value = Bundle.main.object(forInfoDictionaryKey: "KopilkaServerURL") as? String,
              let parsed = URL(string: value), parsed.scheme == "https",
              parsed.host?.isEmpty == false else { return "https://localhost.invalid" }
        return value
    }()''', s)
        assert n == 1
        count += n
    if p.name == "Models.swift":
        s = replace_once(s, 'ModelConfiguration("Koshelek", schema: schema)',
                         'ModelConfiguration("KoshelekVoiceCard", schema: schema, groupContainer: .none, cloudKitDatabase: .none)')
    if p.name == "WidgetStorage.swift":
        s, n = re.subn(r"(static func candidateGroups\(\) -> \[String\] \{)[\s\S]*?(?=\n    \})",
                      r"\1\n        return [defaultGroup]", s, count=1)
        assert n == 1 and ".koshelek.shared" in s
        s = s.replace(".koshelek.shared", ".koshelek.voicecard.shared")
    if p.name == "KoshelekWidget.swift":
        for name in ("KoshelekQuick", "KoshelekDesign"):
            s = replace_once(s, f'let kind = "{name}"', f'let kind = "{name}VoiceCard"')
    if p.name == "project.yml":
        s = replace_once(s, "        UILaunchScreen: {}",
                         '        KopilkaServerURL: "https://localhost.invalid"\n        UILaunchScreen: {}')
        assert s.count("CFBundleDisplayName: Копилка") == 2
        s = s.replace("CFBundleDisplayName: Копилка", "CFBundleDisplayName: Копилка Voice")
    assert not re.search(r"(?:sslip|nip)\.io|ru\.koshelek\.app(?!\.voicecard)|koshelek://", s, re.I), p
    if s != previous:
        p.write_text(s, encoding="utf-8")

assert count == 1
print("Isolated voice-card app, widget, login storage and URL settings.")
