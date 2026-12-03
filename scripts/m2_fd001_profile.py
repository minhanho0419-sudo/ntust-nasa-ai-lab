"""Profile local C-MAPSS FD001 files without changing the inputs."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

FILES = {"train_FD001.txt": 26, "test_FD001.txt": 26, "RUL_FD001.txt": 1}
FIELDS = ["unit", "cycle", "setting_1", "setting_2", "setting_3"] + [
    f"sensor_{index:02}" for index in range(1, 22)
]
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?")


def summarize(values, variation=False):
    if not values:
        return dict(valid=0, excluded=0, minimum=None, maximum=None, mean=None, constant=None)
    low, high = min(values), max(values)
    mean = Fraction(sum(values)) / len(values)
    result = dict(valid=len(values), excluded=0, minimum=str(low), maximum=str(high),
                  mean=None, mean_exact=str(mean), constant=low == high)
    if variation:
        variance = Fraction(sum(value * value for value in values)) / len(values) - mean * mean
    with localcontext() as context:
        context.prec = 40
        result["mean"] = str(Decimal(mean.numerator) / Decimal(mean.denominator))
        if variation:
            result["variance_population_exact"] = str(variance)
            result["stddev_population"] = str(
                (Decimal(variance.numerator) / Decimal(variance.denominator)).sqrt())
    return result


class InvalidRecords(ValueError):
    def __init__(self, filename, errors, valid_rows):
        self.errors = errors
        self.valid_rows = valid_rows
        super().__init__(f"{filename}: {len(errors)} invalid records; "
                         f"physical lines={list(errors)[:20]}; valid records={valid_rows}")


def parse(path, width):
    raw = path.read_bytes()
    rows, blanks, errors = [], [], {}
    for line_number, line in enumerate(raw.decode("ascii", errors="strict").splitlines(), 1):
        tokens = line.split()
        if not tokens:
            blanks.append(line_number)
            continue
        if len(tokens) != width:
            errors[line_number] = {"reason": "incorrect_width", "actual_width": len(tokens)}
            continue
        invalid = [i for i, token in enumerate(tokens, 1) if not NUMBER.fullmatch(token)]
        if invalid:
            errors[line_number] = {"reason": "invalid_or_non_finite_numeric_token", "positions": invalid}
            continue
        values = tuple(map(Decimal, tokens))
        integers = values[:2] if width == 26 else values
        minimum = 1 if width == 26 else 0
        if any(value < minimum or value != value.to_integral_value() for value in integers):
            errors[line_number] = {"reason": "invalid_integer_key_or_label"}
            continue
        rows.append((line_number, tuple(tokens), values))
    if errors or not rows:
        raise InvalidRecords(path.name, errors, len(rows))
    return raw, rows, blanks


def profile(parsed, width, variation=False):
    raw, rows, blanks = parsed
    fields = FIELDS if width == 26 else ["endpoint_rul"]
    columns = list(zip(*(values for _, _, values in rows)))
    result = dict(
        bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), rows=len(rows), columns=width,
        field_order=fields, blank_lines=blanks, duplicates=len(rows) - len({tokens for _, tokens, _ in rows}),
        missing_by_column={name: 0 for name in fields}, missing_total=0,
        non_finite=0, excluded_records=0, parse_errors=0,
        summaries={name: summarize(values, variation) for name, values in zip(fields, columns)},
    )
    if width == 1:
        return result

    by_unit = defaultdict(list)
    key_counts = Counter()
    order_anomalies = 0
    previous = (0, 0)
    for line, _, values in rows:
        unit, cycle = map(int, values[:2])
        order_anomalies += (unit, cycle) < previous
        previous = (unit, cycle)
        by_unit[unit].append((cycle, line, values[5:]))
        key_counts[unit, cycle] += 1

    units = {}
    for unit, records in sorted(by_unit.items()):
        cycles = {cycle for cycle, _, _ in records}
        first, last = min(cycles), max(cycles)
        sensors = list(zip(*(values for _, _, values in records)))
        units[unit] = dict(rows=len(records), cycle_min=first, cycle_max=last,
                           missing_cycles=sorted(set(range(1, last + 1)) - cycles),
                           constant_sensors=[field for field, values in zip(FIELDS[5:], sensors)
                                             if min(values) == max(values)])
    result.update(unit_count=len(units), units=units, order_anomalies=order_anomalies,
                  duplicate_unit_cycle=sum(count - 1 for count in key_counts.values()),
                  cycle_gaps=sum(len(unit["missing_cycles"]) for unit in units.values()),
                  constant_sensors=[name for name in FIELDS[5:] if result["summaries"][name]["constant"]])
    return result


def write_json(path, payload, indent=2):
    path.write_bytes((json.dumps(payload, indent=indent, allow_nan=False) + "\n").encode())


def validate(data_dir, output_dir):
    parsed, manifest, findings = {}, {}, {}
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, width in FILES.items():
        path = data_dir / name
        relative = path.resolve().relative_to(Path.cwd().resolve()).as_posix()
        try:
            raw = path.read_bytes()
            lines = raw.decode("ascii").splitlines()
            distribution = Counter(len(line.split()) for line in lines)
            manifest[name] = dict(source_file=relative, bytes=len(raw), encoding="ASCII strict",
                                  source_sha256=hashlib.sha256(raw).hexdigest(),
                                  physical_lines=len(lines), blank_lines=distribution[0],
                                  width_distribution=dict(sorted(distribution.items())))
            parsed[name] = parse(path, width)
            if raw != parsed[name][0]:
                raise ValueError(f"{name}: source changed during validation")
            manifest[name]["valid_rows"] = len(parsed[name][1])
            manifest[name]["anomaly_lines"] = []
        except InvalidRecords as error:
            manifest[name]["valid_rows"] = error.valid_rows
            manifest[name]["anomaly_lines"] = list(error.errors)
            findings[name] = {"status": "BLOCKED", "error": str(error), "anomalies": error.errors}
        except (OSError, ValueError, ArithmeticError) as error:
            findings[name] = {"status": "BLOCKED", "error": str(error)}
    write_json(output_dir / "manifest.json", {"source_trust": "USER_TRUSTED_LOCAL", "files": manifest})

    index = {"schema": ["unit_id", "cycle", "physical_line"],
             "rul_schema": ["valid_row", "physical_line", "column_position", "test_unit_id", "test_endpoint_cycle"],
             "splits": {}}
    for name, (_, rows, _) in parsed.items():
        split = name.split("_")[0].lower()
        entry = {key: manifest[name][key] for key in ("source_file", "source_sha256")}
        index["splits"][split] = entry
        width = FILES[name]
        fields = FIELDS if width == 26 else ["endpoint_rul"]
        checks = dict(valid_rows=len(rows), finite=True, integer_key_or_label=True,
                      missing_by_column=dict.fromkeys(fields, 0),
                      non_numeric_by_column=dict.fromkeys(fields, 0),
                      non_finite_by_column=dict.fromkeys(fields, 0),
                      duplicate_rows=len(rows) - len({tokens for _, tokens, _ in rows}))
        findings[name] = checks
        if width == 1:
            continue
        entry["rows"] = [(int(values[0]), int(values[1]), line) for line, _, values in rows]
        cycles = defaultdict(list)
        keys = [(unit, cycle) for unit, cycle, _ in entry["rows"]]
        for unit, cycle in keys:
            cycles[unit].append(cycle)
        checks["duplicate_keys"] = len(keys) - len(set(keys))
        checks["order_anomalies"] = sum(b < a for a, b in zip(keys, keys[1:]))
        checks["units"] = {unit: dict(rows=len(seq), cycle_min=min(seq), cycle_max=max(seq),
                                     order_anomalies=sum(b < a for a, b in zip(seq, seq[1:])),
                                     missing_cycles=sorted(set(range(1, max(seq) + 1)) - set(seq)))
                            for unit, seq in sorted(cycles.items())}
    test = findings.get("test_FD001.txt", {}).get("units", {})
    rul = parsed.get("RUL_FD001.txt", (None, [], None))[1]
    aligned = bool(rul) and set(test) == set(range(1, len(rul) + 1))
    if aligned:
        index["splits"]["rul"]["rows"] = [(i, line, 1, i, test[i]["cycle_max"])
                                          for i, (line, _, _) in enumerate(rul, 1)]
    passed = (len(parsed) == len(FILES) and aligned and
              not any(checks.get("duplicate_keys") for checks in findings.values()))
    status = "PASS" if passed else "BLOCKED"
    write_json(output_dir / "validation.json",
               dict(data_validation=status, files=findings, rul_mapping_complete=aligned))
    print(f"{datetime.now().astimezone().isoformat()} DATA_VALIDATION={status}", flush=True)
    if not passed:
        raise ValueError("invalid file, duplicate trajectory key or incomplete test/RUL mapping")
    write_json(output_dir / "raw_index.json", index, indent=None)
    return parsed, manifest


def trends(parsed, manifest, files, output_dir):
    name = "train_FD001.txt"
    profile_train = files[name]
    selection = [(unit, sensor) for unit in (1, 51) for sensor in (2, 9)]
    source = manifest[name]
    observations = []
    for unit, sensor in selection:
        label = f"train_u{unit}_s{sensor:02}"
        position = sensor + 5
        points = sorted((int(values[1]), tokens[position - 1], line)
                        for line, tokens, values in parsed[name][1] if values[0] == unit)
        values = [Decimal(token) for _, token, _ in points]
        low, high = min(values), max(values)
        if low == high or f"sensor_{sensor:02}" in profile_train["units"][unit]["constant_sensors"]:
            raise ValueError(f"nonconstant trend required: {label}")
        first, last = points[0][0], points[-1][0]
        with (output_dir / f"{label}.csv").open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output, lineterminator="\n")
            writer.writerow(("cycle", "raw_value", "split", "unit_id", "sensor", "source_file",
                             "source_sha256", "physical_line", "column_position"))
            writer.writerows((cycle, value, "train", unit, sensor, source["source_file"],
                              source["source_sha256"], line, position) for cycle, value, line in points)
        coordinates = " ".join(f"{82 + 594 * (cycle - first) / (last - first):.3f},"
                               f"{276 - 210 * (value - low) / (high - low):.3f}"
                               for (cycle, _, _), value in zip(points, values))
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 340" role="img">
<title>FD001 train Unit {unit}, Sensor {sensor}, cycles {first} to {last}</title>
<rect width="720" height="340" fill="#f4f8fb"/>
<g font-family="sans-serif" fill="#173047">
<text x="82" y="34" font-size="20">FD001 train · Unit {unit} · Sensor {sensor}</text>
<text x="78" y="69" text-anchor="end" font-size="12">{high}</text>
<text x="78" y="280" text-anchor="end" font-size="12">{low}</text>
<text x="82" y="297" font-size="12">{first}</text>
<text x="676" y="297" text-anchor="end" font-size="12">{last}</text>
<text x="379" y="319" text-anchor="middle" font-size="13">Cycle</text>
</g>
<path d="M82 66 V276 H676 M82 66 H676" fill="none" stroke="#92a7b7"/>
<polyline points="{coordinates}" fill="none" stroke="#00688a" stroke-width="1.6"/>
</svg>
'''
        (output_dir / f"{label}.svg").write_bytes(svg.encode())
        observations.append(dict(split="train", unit_id=unit, sensor=sensor, cycle_start=first,
                                 cycle_end=last, count=len(points), first_raw=points[0][1],
                                 last_raw=points[-1][1], endpoint_delta=str(values[-1] - values[0]),
                                 minimum=str(low), maximum=str(high), first_raw_line=points[0][2],
                                 last_raw_line=points[-1][2], column_position=position,
                                 source_file=source["source_file"], source_sha256=source["source_sha256"]))
        if (unit, sensor) == selection[0]:
            cycle, token, line = points[0]
            write_json(output_dir / "query_example.json", dict(
                request=dict(split="train", unit_id=unit, cycle=cycle, sensor=sensor,
                             cycle_start=first, cycle_end=first),
                response=dict(status="ok", dataset="NASA C-MAPSS FD001",
                              source_trust="USER_TRUSTED_LOCAL", split="train", unit_id=unit,
                              sensor=sensor, selected_cycle=cycle, cycle_start=first, cycle_end=first,
                              points=[dict(cycle=cycle, raw_value=token, source_file=source["source_file"],
                                           source_sha256=source["source_sha256"], physical_line=line,
                                           column_position=position)])))
    write_json(output_dir / "trend_observations.json", observations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--revision-dir", type=Path)
    args = parser.parse_args()
    inputs = [args.data_dir / name for name in FILES]
    if args.output.resolve() in {path.resolve() for path in inputs}:
        parser.error("output must be distinct from inputs")
    try:
        if args.revision_dir:
            parsed, manifest = validate(args.data_dir, args.revision_dir)
            print(f"{datetime.now().astimezone().isoformat()} START_QUALITY_AND_TRENDS", flush=True)
        else:
            parsed = {name: parse(args.data_dir / name, width) for name, width in FILES.items()}
        with localcontext() as context:
            context.prec = 80  # FD001 tokens have modest precision; see source and rules report.
            files = {name: profile(parsed[name], width, bool(args.revision_dir))
                     for name, width in FILES.items()}
        test = files["test_FD001.txt"]
        if set(test["units"]) != set(range(1, files["RUL_FD001.txt"]["rows"] + 1)):
            raise ValueError("test unit IDs do not align with the RUL vector")
        payload = dict(dataset="NASA C-MAPSS FD001", files=files)
        if args.revision_dir:
            trends(parsed, manifest, files, args.revision_dir)
            for name, (raw, _, _) in parsed.items():
                if (args.data_dir / name).read_bytes() != raw:
                    write_json(args.revision_dir / "validation.json",
                               dict(data_validation="BLOCKED", changed_input=name))
                    raise ValueError(f"{name}: source changed during analysis")
        write_json(args.output, payload)
    except (OSError, ValueError, ArithmeticError) as error:
        parser.exit(1, f"FD001 profile failed: {error}\n")
    for name, info in files.items():
        print(f"{name}: rows={info['rows']} columns={info['columns']} sha256={info['sha256']}")


if __name__ == "__main__":
    main()
