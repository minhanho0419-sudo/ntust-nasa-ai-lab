"""Independently verify the FD001 profile and official archive correspondence."""
import argparse
from collections import Counter
from contextlib import nullcontext
import csv
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean, pvariance
from xml.etree import ElementTree
from zipfile import ZipFile


def check(condition, label):
    if not condition:
        raise ValueError(f"verification failed: {label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument("archive", type=Path, nargs="?")
    parser.add_argument("--revision-dir", type=Path)
    args = parser.parse_args()
    files = json.loads(args.profile.read_bytes())["files"]

    revision = args.revision_dir
    index = json.loads((revision / "raw_index.json").read_bytes()) if revision else None
    if revision:
        manifest = json.loads((revision / "manifest.json").read_bytes())
        validation = json.loads((revision / "validation.json").read_bytes())
        check(manifest["source_trust"] == "USER_TRUSTED_LOCAL" and
              validation["data_validation"] == "PASS" and validation["rul_mapping_complete"],
              "manifest trust and validation result")
    groups_by_split = {}
    with ZipFile(args.archive) if args.archive else nullcontext() as archive:
        if archive:
            print("NASA archive SHA-256:", sha256(args.archive.read_bytes()).hexdigest())
            print("NASA readme.txt SHA-256:", sha256(archive.read("readme.txt")).hexdigest())
        for name in (*files, *(["Damage Propagation Modeling.pdf"] if archive else [])):
            raw = (args.data / name).read_bytes()
            digest = sha256(raw).hexdigest()
            if archive:
                check(raw == archive.read(name), f"archive bytes {name}")
                print(f"Official archive bytes match: {name}, {len(raw)} bytes, {digest}")
            if name not in files:
                continue
            info = files[name]
            physical = raw.splitlines()
            records = [(line, re.findall(rb"[^ \t]+", data))
                       for line, data in enumerate(physical, 1) if data.strip()]
            width = 1 if name.startswith("RUL") else 26
            check(len(records) == info["rows"] and width == info["columns"]
                  and all(len(tokens) == width for _, tokens in records), f"shape {name}")
            check(digest == info["sha256"] and len(raw) == info["bytes"], f"integrity {name}")
            if revision:
                entry = manifest["files"][name]
                width_counts = Counter(str(len(line.split())) for line in physical)
                check(entry["physical_lines"] == len(physical) and entry["valid_rows"] == len(records)
                      and entry["width_distribution"] == width_counts and entry["source_sha256"] == digest
                      and entry["blank_lines"] == width_counts["0"] and entry["bytes"] == len(raw)
                      and not entry["anomaly_lines"], f"physical manifest {name}")
            check([line for line, data in enumerate(physical, 1) if not data.strip()]
                  == info["blank_lines"], f"blank lines {name}")
            duplicates = sum(count - 1 for count in Counter(tuple(t) for _, t in records).values())
            check(duplicates == info["duplicates"], f"duplicates {name}")
            expected_fields = (["endpoint_rul"] if width == 1 else
                               ["unit", "cycle", "setting_1", "setting_2", "setting_3"] +
                               [f"sensor_{i:02}" for i in range(1, 22)])
            check(expected_fields == info["field_order"], f"column order {name}")
            check(info["missing_by_column"] == dict.fromkeys(expected_fields, 0)
                  and all(info[field] == 0 for field in
                          ("missing_total", "non_finite", "excluded_records", "parse_errors")),
                  f"missing/non-finite/exclusions {name}")
            values = [(line, [Fraction(token.decode("ascii")) for token in tokens])
                      for line, tokens in records]
            for field, column in zip(expected_fields, zip(*(v for _, v in values))):
                stats = info["summaries"][field]
                check((len(column), 0, min(column), max(column), mean(column), min(column) == max(column))
                      == (stats["valid"], stats["excluded"], Fraction(stats["minimum"]),
                          Fraction(stats["maximum"]), Fraction(stats["mean_exact"]), stats["constant"]),
                      f"stats {name}/{field}")
                if revision:
                    variance = pvariance(column)
                    check(variance == Fraction(stats["variance_population_exact"]), f"variance {name}/{field}")
                    with localcontext() as context:
                        context.prec = 40
                        deviation = (Decimal(variance.numerator) / Decimal(variance.denominator)).sqrt()
                    check(deviation == Decimal(stats["stddev_population"]), f"stddev {name}/{field}")
            print(f"PASS {name}: shape, field order, hashes, blanks, duplicates, missing, and all exact summaries")
            if width == 1:
                continue

            groups = {}
            keys = []
            for line, vals in values:
                unit, cycle = vals[:2]
                check(unit.denominator == cycle.denominator == 1 and min(unit, cycle) >= 1,
                      f"integer Unit/Cycle {name}")
                groups.setdefault(int(unit), []).append((int(cycle), line, vals))
                keys.append((unit, cycle))
            check(len(groups) == info["unit_count"] == len(info["units"]) == 100,
                  f"unit count {name}")
            if revision:
                split = name.split("_")[0]
                groups_by_split[split] = (groups, physical)
                entry = index["splits"][split]
                check(entry["source_sha256"] == digest and entry["source_file"] == manifest["files"][name]["source_file"]
                      and entry["rows"] == [[int(row[0]), int(row[1]), line] for line, row in values],
                      f"full raw index {split}")
            check(len(keys) - len(set(keys)) == info["duplicate_unit_cycle"]
                  and sum(b < a for a, b in zip(keys, keys[1:])) == info["order_anomalies"],
                  f"keys and order {name}")
            gaps = 0
            for unit, rows in groups.items():
                cycles = {row[0] for row in rows}
                missing = sorted(set(range(1, max(cycles) + 1)).difference(cycles))
                constant = [expected_fields[index] for index in range(5, width)
                            if len({item[2][index] for item in rows}) == 1]
                check(info["units"][str(unit)] == dict(rows=len(rows), cycle_min=min(cycles),
                      cycle_max=max(cycles), missing_cycles=missing, constant_sensors=constant),
                      f"unit profile {name}/{unit}")
                gaps += len(missing)
            check(gaps == info["cycle_gaps"], f"gap total {name}")
            check(info["constant_sensors"] == [field for field in expected_fields[5:]
                  if info["summaries"][field]["constant"]], f"whole-file constants {name}")
            ordering = sorted(groups)
            for unit, sensor in zip((ordering[0], ordering[len(ordering)//2], ordering[-1]), (2, 9, 21)):
                ordered = sorted(groups[unit])
                profiled = info["units"][str(unit)]
                for bound, (cycle, line, vals) in zip(("min", "max"), (ordered[0], ordered[-1])):
                    position = sensor + 5
                    raw_token = physical[line - 1].split()[position - 1].decode("ascii")
                    check(cycle == profiled[f"cycle_{bound}"] and
                          Fraction(raw_token) == vals[position - 1], f"sample {name}/{unit}/{cycle}")
                    print(f"PASS sample {name}: Unit={unit} Cycle={cycle} line={line} "
                          f"Sensor={sensor} position={position} raw_value={raw_token}")
            print(f"PASS {name}: all Unit ranges, keys, order, gaps and constant classifications")
    if revision:
        verify_revision(args.data, revision, index, groups_by_split)


def verify_revision(data, revision, index, groups_by_split):
    rul_bytes = (data / "RUL_FD001.txt").read_bytes()
    rul_valid_lines = [i for i, line in enumerate(rul_bytes.splitlines(), 1) if line.strip()]
    test_groups = groups_by_split["test"][0]
    expected = [[unit, line, 1, unit, max(row[0] for row in test_groups[unit])]
                for unit, line in enumerate(rul_valid_lines, 1)]
    rul = index["splits"]["rul"]
    check(rul["rows"] == expected and rul["source_sha256"] == sha256(rul_bytes).hexdigest()
          and rul["source_file"].endswith("/RUL_FD001.txt"), "all RUL index rows")
    print("PASS full train/test physical indexes and all RUL alignments")

    observations = json.loads((revision / "trend_observations.json").read_bytes())
    groups, physical = groups_by_split["train"]
    train = index["splits"]["train"]
    check({(row["unit_id"], row["sensor"]) for row in observations}
          == {(1, 2), (1, 9), (51, 2), (51, 9)}, "four trend selections")
    for item in observations:
        unit, sensor = item["unit_id"], item["sensor"]
        position = sensor + 5
        label = f"train_u{unit}_s{sensor:02}"
        with (revision / f"{label}.csv").open(encoding="utf-8", newline="") as source:
            table = list(csv.DictReader(source))
        raw_rows = sorted(groups[unit])
        expected_rows = [dict(cycle=str(cycle), raw_value=physical[line - 1].split()[position - 1].decode(),
                              split="train", unit_id=str(unit), sensor=str(sensor), physical_line=str(line),
                              source_file=train["source_file"], source_sha256=train["source_sha256"],
                              column_position=str(position)) for cycle, line, _ in raw_rows]
        check(table == expected_rows, f"all trend CSV raw values {label}")
        ys = [Fraction(row["raw_value"]) for row in table]
        xs = [int(row["cycle"]) for row in table]
        lo, hi = min(ys), max(ys)
        check(lo < hi and (item["count"], item["cycle_start"], item["cycle_end"]) == (len(xs), xs[0], xs[-1])
              and (Fraction(item["minimum"]), Fraction(item["maximum"]), Fraction(item["endpoint_delta"]))
              == (lo, hi, ys[-1] - ys[0]) and item["first_raw"] == table[0]["raw_value"]
              and item["last_raw"] == table[-1]["raw_value"]
              and (item["first_raw_line"], item["last_raw_line"], item["column_position"])
              == (int(table[0]["physical_line"]), int(table[-1]["physical_line"]), position)
              and item["split"] == "train" and item["source_file"] == train["source_file"]
              and item["source_sha256"] == train["source_sha256"], f"observations {label}")
        svg = ElementTree.parse(revision / f"{label}.svg")
        polyline = svg.find("{*}polyline")
        labels = [node.text for node in svg.findall(".//{*}text")]
        check(f"FD001 train · Unit {unit} · Sensor {sensor}" in labels
              and all(t in labels for t in (str(xs[0]), str(xs[-1]), item["minimum"], item["maximum"])),
              f"SVG labels {label}")
        pixels = [tuple(map(float, pair.split(","))) for pair in polyline.attrib["points"].split()]
        projected = [(82 + 594 * Fraction(x - xs[0], xs[-1] - xs[0]), 276 - 210 * (y - lo) / (hi - lo))
                     for x, y in zip(xs, ys)]
        check(len(pixels) == len(projected) and all(abs(x - a) < 0.00051 and abs(y - b) < 0.00051
              for (x, y), (a, b) in zip(pixels, projected)), f"SVG coordinate parity {label}")
        print(f"PASS {label}: {len(xs)} CSV values, SVG points, and exact endpoint/min/max observations")

    example = json.loads((revision / "query_example.json").read_bytes())
    request, response = example["request"], example["response"]
    check(request["split"] == response["split"] == "train" and request["unit_id"] == response["unit_id"]
          and request["sensor"] == response["sensor"] and response["status"] == "ok"
          and response["source_trust"] == "USER_TRUSTED_LOCAL"
          and request["cycle"] == response["selected_cycle"] == request["cycle_start"] == request["cycle_end"]
          == response["cycle_start"] == response["cycle_end"] and len(response["points"]) == 1,
          "query contract example")
    point = response["points"][0]
    cycle, line, _ = next(row for row in groups[request["unit_id"]] if row[0] == request["cycle"])
    position = request["sensor"] + 5
    check(point == dict(cycle=cycle, column_position=position, physical_line=line,
                        raw_value=physical[line - 1].split()[position - 1].decode(),
                        source_file=train["source_file"], source_sha256=train["source_sha256"]),
          "query example to physical line and column")
    print(f"PASS query example: train Unit {request['unit_id']} Cycle {cycle}, "
          f"line {line}, column {position}, value {point['raw_value']}")


if __name__ == "__main__":
    main()
