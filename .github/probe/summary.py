"""Print unit test totals and failures, or linter findings in matching files."""
import glob
import json
import sys
import xml.etree.ElementTree as ET


def print_tests(pattern):
    total = failures = errors = skipped = 0
    problems = []
    for path in sorted(glob.glob(pattern, recursive=True)):
        root = ET.parse(path).getroot()
        suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
        for suite in suites:
            for case in suite.findall("testcase"):
                total += 1
                name = f"{case.get('classname')}.{case.get('name')}"
                if case.find("skipped") is not None:
                    skipped += 1
                for kind in ("failure", "error"):
                    node = case.find(kind)
                    if node is None:
                        continue
                    if kind == "failure":
                        failures += 1
                    else:
                        errors += 1
                    message = (node.get("message") or node.text or "").strip()
                    frames = [line.strip() for line in (node.text or "").splitlines()
                              if "org.catrobat" in line and line.strip().startswith("at ")]
                    message = message[:1500] + "".join(f"\n      {frame}" for frame in frames[:8])
                    problems.append((kind, name, message))
    print(f"TESTS total={total} failures={failures} errors={errors} skipped={skipped}")
    for kind, name, message in problems:
        print(f"  {kind.upper()}: {name}")
        print(f"    {message}")


def print_sarif(path, needle):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        print(f"SARIF {path}: not found")
        return
    results = [result for run in data.get("runs", []) for result in run.get("results", [])]
    hits = []
    for result in results:
        for location in result.get("locations", []):
            physical = location.get("physicalLocation", {})
            uri = physical.get("artifactLocation", {}).get("uri", "")
            if needle in uri:
                line = physical.get("region", {}).get("startLine")
                text = result.get("message", {}).get("text", "")[:300]
                hits.append(f"{uri}:{line} {result.get('ruleId')} {text}")
    print(f"SARIF {path}: {len(results)} findings, {len(hits)} in files matching '{needle}'")
    for hit in hits:
        print(f"  {hit}")


if __name__ == "__main__":
    if sys.argv[1] == "tests":
        print_tests(sys.argv[2])
    else:
        for sarif_path in sys.argv[3:]:
            print_sarif(sarif_path, sys.argv[2])
