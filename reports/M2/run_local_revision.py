"""Run and record two local-only M2 reproductions and independent verification."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

DATA = Path("data/FD001")
REPORTS = Path("reports/M2")
OUT = REPORTS / "local_trusted"
BASELINE = REPORTS / "dataset_profile.json"
TAIPEI = timezone(timedelta(hours=8))
FILES = ("train_FD001.txt", "test_FD001.txt", "RUL_FD001.txt")


def hashes():
    return {name: sha256((DATA / name).read_bytes()).hexdigest() for name in FILES}


def main():
    OUT.mkdir(exist_ok=True)
    evidence = dict(cwd=str(Path.cwd()), python=platform.python_version(), os=platform.platform(),
                    dependencies="Python standard library only", runs=[])
    baseline = json.loads(BASELINE.read_bytes())["files"]
    expected = {name: baseline[name]["sha256"] for name in FILES}

    def run(command):
        pre = hashes()
        start = datetime.now(TAIPEI).isoformat()
        result = subprocess.run(command, check=False, capture_output=True, encoding="utf-8")
        end = datetime.now(TAIPEI).isoformat()
        post = hashes()
        evidence["runs"].append(dict(command=subprocess.list2cmdline(command), start=start, end=end,
                                     exit_code=result.returncode, stdout=result.stdout, stderr=result.stderr,
                                     sha256_before=pre, sha256_after=post))
        print(result.stdout, end="")
        print(result.stderr, end="", file=sys.stderr)
        print(f"Exit Code: {result.returncode}", flush=True)
        if result.returncode or pre != post or pre != evidence["initial_sha256"]:
            raise ValueError("failed run or changed inputs")

    def profile(dirpath):
        run(["python", "scripts/m2_fd001_profile.py", "--data-dir", DATA.as_posix(),
             "--output", (dirpath / "dataset_profile.json").as_posix(), "--revision-dir", dirpath.as_posix()])

    try:
        evidence.update(initial_sha256=hashes(), established_profile_sha256=expected)
        evidence["matches_historical_inputs"] = {name: evidence["initial_sha256"][name] == expected[name]
                                                 for name in FILES}
        profile(OUT)
        with TemporaryDirectory(prefix="m2-rerun-", dir=REPORTS) as temporary:
            second = Path(temporary).relative_to(Path.cwd())
            profile(second)
            files = sorted(path.name for path in second.iterdir())
            evidence["reproduction"] = {
                name: dict(byte_identical=(second / name).read_bytes() == (OUT / name).read_bytes(),
                           sha256=sha256((OUT / name).read_bytes()).hexdigest()) for name in files}
            if not all(item["byte_identical"] for item in evidence["reproduction"].values()):
                raise ValueError("deterministic reproduction mismatch")
        run(["python", "reports/M2/verify_profile.py", DATA.as_posix(),
             (OUT / "dataset_profile.json").as_posix(), "--revision-dir", OUT.as_posix()])
        current = json.loads((OUT / "dataset_profile.json").read_bytes())["files"]
        evidence["historical_profile_comparison"] = {}
        for name in FILES:
            if not evidence["matches_historical_inputs"][name]:
                evidence["historical_profile_comparison"][name] = "changed input; recomputed only"
                continue
            new = current[name]
            old = baseline[name]
            result = {key: new[key] for key in old}
            result["summaries"] = {field: {key: new["summaries"][field][key] for key in stats}
                                   for field, stats in old["summaries"].items()}
            if result != old:
                raise ValueError(f"historical profile mismatch on identical source: {name}")
            evidence["historical_profile_comparison"][name] = "all prior profile fields agree"
        evidence["result"] = "PASS"
    except (OSError, ValueError) as error:
        evidence.update(result="BLOCKED", error=str(error))
        raise
    finally:
        (OUT / "execution_evidence.json").write_bytes((json.dumps(evidence, indent=2) + "\n").encode())


if __name__ == "__main__":
    main()
