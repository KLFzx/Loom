"""swift.py <flags of swift test>: runs all tests of the package in groups. Tests that a crash kept from running run again by class, and each failure runs twice more."""
import collections, os, re, subprocess, sys
from pathlib import Path

out = Path(os.environ["GITHUB_WORKSPACE"]) / "out"
out.mkdir(exist_ok=True)
flags = sys.argv[1:]
line = re.compile(r"Test Case '(?:-\[)?([^']+?)\]?' (passed|failed|skipped)")


def swift(name, *extra):
    try:
        done = subprocess.run(["swift", "test", "--skip-build", *flags, *extra], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=1200)
        text, code = done.stdout.decode("utf-8", "replace"), done.returncode
    except subprocess.TimeoutExpired as error:
        text, code = (error.stdout or b"").decode("utf-8", "replace") + "\nTIMEOUT", -1
    (out / f"{name}.txt").write_text(text, encoding="utf-8")
    found = {}
    for test, result in line.findall(text):
        found[test.split(".")[-2].split()[-1] + "." + test.split(".")[-1] if "." in test else test.replace(" ", ".")] = result
    return found, text, code


listed = subprocess.run(["swift", "test", "list", "--skip-build", *flags], capture_output=True, text=True, encoding="utf-8", errors="replace")
tests = [t.strip() for t in listed.stdout.splitlines() if re.match(r"^\w+\.\w+/\w+", t.strip())]
(out / "list.txt").write_text("\n".join(tests), encoding="utf-8")
print(f"listed: {len(tests)}", listed.stderr[-2000:] if not tests else "", flush=True)
classes = collections.defaultdict(list)
for t in tests:
    path, method = t.split("/", 1)
    classes[path].append(method.split("(")[0])

results, crashed = {}, []
groups = ([("all", [])] if os.environ.get("GROUPS") != "letters" else
          [(g, ["--filter", rf"LoomTests\.{g}"]) for g in ("[A-D]", "[E-K]", "[L-P]", "[Q-Z]")] + [("physics", ["--filter", "Loom3DPhysicsTests"])])
for i, (label, extra) in enumerate(groups):
    found, text, code = swift(f"group{i}", *extra)
    results.update(found)
    swift_testing = [l for l in text.splitlines() if l.startswith(("✘", "Test run with")) or "✘" in l[:3]]
    print(f"group {label}: exit {code}, {len(found)} XCTest results", *swift_testing[:20], sep="\n", flush=True)

for path, methods in classes.items():
    cls = path.split(".")[-1]
    missing = [m for m in methods if f"{cls}.{m}" not in results]
    if not missing:
        continue
    found, text, code = swift(f"class-{path}", "--filter", "^" + re.escape(path) + "/")
    results.update(found)
    for m in [m for m in methods if f"{cls}.{m}" not in results]:
        found, text, code = swift(f"one-{path}-{m}", "--filter", "^" + re.escape(f"{path}/{m}") + "$")
        results.update(found)
        if f"{cls}.{m}" not in results:
            crashed.append(f"{path}/{m}")
            print(f"NO RESULT {path}/{m}: exit {code}\n{text[-2500:]}", flush=True)

failed = sorted(t for t, r in results.items() if r == "failed")
count = collections.Counter(results.values())
print(f"TOTAL {dict(count)}, listed {len(tests)}, no result {len(crashed)}")
for name in failed:
    cls, method = name.split(".", 1)
    path = next((p for p in classes if p.split(".")[-1] == cls), cls)
    again = []
    for n in (1, 2):
        found, text, code = swift(f"again{n}-{path}-{method}", "--filter", "^" + re.escape(f"{path}/{method}") + "$")
        again.append(found.get(name, f"no result, exit {code}"))
    print(f"\nFAILED {path}/{method}: alone {again}")
    whole = "\n".join(p.read_text(encoding="utf-8") for p in sorted(out.glob("group*.txt")) + sorted(out.glob("class-*.txt")))
    print(*[l[:600] for l in whole.splitlines() if method in l and ("error" in l or "failed" in l)][:8], sep="\n", flush=True)
