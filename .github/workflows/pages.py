import collections, json, os, re, subprocess, sys
from pathlib import Path

WORDS = ("the cursor", "the blend mode", "the truncation", "the font design")

def profile(app, out):
    base, out = Path(app) / "packages/LoomTelegram/Sources/LoomTelegram/Resources", Path(out)
    out.mkdir(parents=True)
    text = lambda p: p.read_text(encoding="utf-8").replace("\r\n", "\n")
    alphas = [0.6 * (1 - t**3 * (t * (t * 6 - 15) + 10)) for t in (i / 32 for i in range(33))]
    colors = "[" + ", ".join(f"color(.background, opacity: {a})" for a in [0.6] + alphas) + "]"
    stops = "[0.0, " + ", ".join(str(0.4 + 0.6 * i / 32) for i in range(33)) + "]"
    expand = lambda s: s.removesuffix("\n").replace("{{barFadeColors}}", colors).replace("{{barFadeStops}}", stops)
    prelude = expand(text(base / "prelude.loom"))
    for f in sorted((base / "families").glob("*.loom")):
        prelude += f"\n//@family {f.stem}\n" + text(f)
    contracts, made = json.loads(text(base / "contracts.json"))["contracts"], ""
    component = lambda n: contracts.get(n, {}).get("component", n)
    for name in sorted(contracts):
        c = contracts[name]
        if "base" not in c: continue
        keys = [re.match(r"[^ =:]*", p).group() for p in c["parameters"]]
        args = [f"{c.get('map', {}).get(k, k)}: {k}" for k in keys] + ([f"variant: .{c['variant']}"] if "variant" in c else [])
        call = f"{component(c['base'])}({', '.join(args)})" + (" { content }" if c.get("content") else "")
        made += f"component {component(name)}({', '.join(c['parameters'])}) {{ {call} }}\n"
    prelude += "\n//@family contracts\n" + made
    (out / "prelude.loom").write_text(expand(prelude), encoding="utf-8", newline="\n")
    libraries = []
    for lib in json.loads(text(base / "TelegramLibraries.json")):
        if lib.get("scope") == "host": continue
        functions = []
        for f in lib["functions"]:
            name = f["name"] if f["name"].startswith(lib["name"] + ".") else lib["name"] + "." + f["name"]
            made = {"name": name, "parameters": f.get("parameters", []), "optional": f.get("optional", 0),
                    "kind": f["kind"], "access": f["access"], "summary": f["summary"]}
            if f.get("returnType"): made["returnType"] = f["returnType"]
            functions.append(made)
        data = {"name": lib["name"], "summary": lib["summary"], "functions": functions}
        if lib.get("binding"): data["binding"] = lib["binding"]
        (out / f"{lib['name']}.json").write_text(json.dumps(data), encoding="utf-8")
        libraries.append(f"{lib['name']}.json")
    (out / "modules").mkdir()
    modules = {}
    for f in sorted((base / "modules").glob("*.loom")):
        if f.name.endswith(".test.loom"): continue
        (out / "modules" / f.name).write_text(text(f), encoding="utf-8", newline="\n")
        modules["telegram:" + f.stem] = "modules/" + f.name
    (out / "profile.json").write_text(json.dumps({"name": "Telegram", "prelude": "prelude.loom", "libraries": libraries, "modules": modules}), encoding="utf-8")

def check(loomc, root, out, *extra):
    root, rows, totals = Path(root).resolve(), [], collections.Counter()
    folders = sorted({p.parent for p in root.rglob("*.loom") if ".git" not in p.parts})
    folders = [f for f in folders if not any(p in folders for p in f.parents)]
    def one(folder):
        run = subprocess.run([loomc, "check", str(folder), "--json", *extra], capture_output=True, text=True, encoding="utf-8")
        try: return folder, run.returncode, json.loads(run.stdout)
        except ValueError: return folder, run.returncode, run.stdout[-300:] + run.stderr[-300:]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as pool: results = list(pool.map(one, folders))
    for folder, code, report in results:
        if isinstance(report, str): print("NO REPORT", folder, code, report); totals["no report"] += 1; continue
        totals["checked"] += report.get("checked", 0)
        for issue in report["issues"]:
            totals[issue["severity"]] += 1
            rows.append("\t".join([issue["severity"], os.path.relpath(issue["file"], root) if os.path.isabs(issue["file"]) else issue["file"],
                                   str(issue.get("line")), str(issue.get("column")), issue["message"].replace("\n", " ").replace(str(root), "")]))
    Path(out).write_text("\n".join(sorted(rows)) + "\n", encoding="utf-8")
    print("folders", len(folders), "files", sum(1 for _ in root.rglob("*.loom")), dict(totals))
    errors = collections.Counter(re.sub(r'["\'`].*?["\'`]|\d+', "…", r.split("\t")[4])[:110] for r in rows if r.startswith("error"))
    for message, count in errors.most_common(12): print(f"  error x{count}: {message}")

KNOWN = {
    "cursor": "arrow pointingHand iBeam iBeamVertical crosshair openHand closedHand resizeLeftRight resizeUpDown resizeLeft resizeRight resizeUp resizeDown operationNotAllowed dragCopy dragLink contextualMenu pointer hand text ibeam ew resizeHorizontal resizeVertical resizeNorthWestSouthEast resizeNorthEastSouthWest disappearingItem",
    "blend": "multiply screen overlay darken lighten colorDodge colorBurn softLight hardLight difference exclusion hue saturation color luminosity linearBurn linearDodge plusL subtract divide sourceOut destinationOut copy plusD",
    "truncation": "tail middle head balance clip start", "design": "default rounded serif monospaced app mono"}
KNOWN = {k: set(v.split()) for k, v in KNOWN.items()}
KNOWN["lineBreak"], KNOWN["fontDesign"] = KNOWN["truncation"], KNOWN["design"]
CALL = re.compile(r"\.(cursor|blend|truncation|lineBreak|fontDesign)\(|\b(design|cursor|blend|truncation|lineBreak|fontDesign):\s*")
NAME = re.compile(r'(==|!=)?\s*(?:"([^"\\\n]*)"|(?<![\w)\].])\.([A-Za-z]\w*))\s*(==|!=)?')

def scan(root):
    seen, odd, files = collections.Counter(), [], 0
    for path in sorted(p for p in Path(root).rglob("*") if p.suffix in (".loom", ".swift") and ".git" not in p.parts and p.is_file()):
        text = path.read_text(encoding="utf-8", errors="replace"); files += path.suffix == ".loom"
        if path.suffix == ".swift": text = text.replace('\\"', '"')
        for m in CALL.finditer(text):
            kind, at, depth = m.group(1) or m.group(2), m.end(), 0
            end = at
            while end < len(text) and end - at < 400:
                c = text[end]
                if c in "([{": depth += 1
                elif c in ")]}":
                    if depth == 0: break
                    depth -= 1
                elif c in ",\n;" and depth == 0: break
                end += 1
            for n in NAME.finditer(text[at:end]):
                name = n.group(2) if n.group(2) is not None else n.group(3)
                if n.group(1) or n.group(4) or not name: continue
                known = name in KNOWN[kind] or kind == "blend" and name.removesuffix("BlendMode") in KNOWN[kind]
                if path.suffix == ".loom": seen[f"{kind} {'known' if known else 'other'}"] += 1
                if not known: odd.append(f"{path.relative_to(root).as_posix()}:{text.count(chr(10), 0, m.start()) + 1}: {kind} {name}")
    print("loom files", files, dict(seen))
    for line in odd:
        if ".loom:" in line: print("  " + line)
    print("in Swift, for reading only:")
    for line in odd:
        if ".swift:" in line: print("  " + line)

def compare(before, after, canary):
    read = lambda p: collections.Counter(Path(p).read_text(encoding="utf-8").splitlines())
    a, b = read(before), read(after)
    new, gone = b - a, a - b
    print(f"{len(a)} -> {len(b)} issues, {sum(new.values())} new, {sum(gone.values())} gone")
    for line in sorted(new.elements()): print("NEW ", line)
    for line in sorted(gone.elements()): print("GONE", line)
    canaries = [l for l in new if "zz_canary" in l]
    assert not int(canary) or len(canaries) == 5, canaries
    assert not gone

globals()[sys.argv[1]](*sys.argv[2:])
