#!/usr/bin/env python3
"""Summarise a Kover/JaCoCo XML coverage report.

Prints totals, a UI vs non-UI split, per-package and per-file line/branch coverage,
and the uncovered line ranges of the worst files.
Usage: python3 coverage_summary.py report.xml [--top 15] [--ui-regex REGEX] [--exclude-dto]
(Python 3.8+, standard library only, no network.)
"""
import argparse
import re
import xml.etree.ElementTree as ET


def counters(node):
    out = {"LINE": [0, 0], "BRANCH": [0, 0]}
    for c in node.findall("counter"):
        t = c.get("type")
        if t in out:
            out[t] = [int(c.get("missed", 0)), int(c.get("covered", 0))]
    return out


def pct(missed, covered):
    total = missed + covered
    return "n/a" if total == 0 else f"{100.0 * covered / total:.1f}%"


def ranges(numbers):
    numbers = sorted(numbers)
    out, start, prev = [], None, None
    for n in numbers:
        if start is None:
            start = prev = n
        elif n == prev + 1:
            prev = n
        else:
            out.append(f"{start}-{prev}" if start != prev else str(start))
            start = prev = n
    if start is not None:
        out.append(f"{start}-{prev}" if start != prev else str(start))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--ui-regex", default=r"(^|/)ui(/|$)|Screen\.(kt|swift|dart|tsx?)$|View\.(kt|swift)$|Widget|Composable",
                    help="regex on 'package/File' that marks UI code")
    ap.add_argument("--logic-regex", default=r"ViewModel|Presenter|Store|Reducer|UiState|Intent|Model\.(kt|swift|dart)$",
                    help="files matching this are counted as logic even inside UI packages")
    args = ap.parse_args()
    ui, logic = re.compile(args.ui_regex), re.compile(args.logic_regex)

    root = ET.parse(args.report).getroot()
    total = counters(root)
    print(f"TOTAL  line {pct(*total['LINE'])}  branch {pct(*total['BRANCH'])}"
          f"  (lines {total['LINE'][1]}/{sum(total['LINE'])}, branches {total['BRANCH'][1]}/{sum(total['BRANCH'])})")

    files, split = [], {"UI": {"LINE": [0, 0], "BRANCH": [0, 0]}, "logic": {"LINE": [0, 0], "BRANCH": [0, 0]}}
    print("\n# Packages")
    for pkg in root.findall("package"):
        pc = counters(pkg)
        name = pkg.get("name", "")
        print(f"  {pct(*pc['LINE']):>7} line  {pct(*pc['BRANCH']):>7} branch  {sum(pc['LINE']):>6} lines  {name}")
        for sf in pkg.findall("sourcefile"):
            fc = counters(sf)
            path = f"{name}/{sf.get('name')}"
            missed_lines = [int(l.get("nr")) for l in sf.findall("line") if int(l.get("ci", 0)) == 0 and int(l.get("mi", 0)) > 0]
            partial = [int(l.get("nr")) for l in sf.findall("line") if int(l.get("mb", 0)) > 0]
            files.append((path, fc, missed_lines, partial))
            bucket = split["UI" if ui.search(path) and not logic.search(path) else "logic"]
            for t in ("LINE", "BRANCH"):
                bucket[t][0] += fc[t][0]
                bucket[t][1] += fc[t][1]

    print("\n# UI vs logic (UI = --ui-regex minus --logic-regex; adjust both to the project)")
    for k, v in split.items():
        print(f"  {k:<7} line {pct(*v['LINE'])}  branch {pct(*v['BRANCH'])}  ({sum(v['LINE'])} lines)")

    print(f"\n# Files with the most missed lines (top {args.top})")
    files.sort(key=lambda f: f[1]["LINE"][0], reverse=True)
    for path, fc, missed, partial in files[: args.top]:
        print(f"  {pct(*fc['LINE']):>7} line  {pct(*fc['BRANCH']):>7} branch  missed {fc['LINE'][0]:>5}  {path}")
        if missed:
            print(f"          uncovered lines: {', '.join(ranges(missed)[:20])}")
        if partial:
            print(f"          lines with missed branches: {', '.join(ranges(partial)[:20])}")

    suspicious = [p for p, *_ in files if re.search(r"_Impl|generated|serializer|ComposableSingletons|Constructor", p)]
    if suspicious:
        print("\n# Possibly generated code still in the report (check your excludes)")
        for p in suspicious[:30]:
            print(f"  {p}")


if __name__ == "__main__":
    main()
