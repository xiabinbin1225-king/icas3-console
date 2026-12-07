"""Assemble the BetterMEB package from a built agent + launcher.

Usage: python3 tools/build_plugin.py --dist dist --out release
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin" / "bench-console"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=ROOT / "dist", help="directory with agent.jar/launcher.jar")
    parser.add_argument("--out", type=Path, default=ROOT / "release")
    args = parser.parse_args()

    for name in ("agent.jar", "launcher.jar"):
        if not (args.dist / name).is_file():
            raise SystemExit(f"missing {name} in {args.dist}; run tools/build_agent.py first")
        shutil.copyfile(args.dist / name, PLUGIN / "hmi" / name)
    shutil.copyfile(ROOT / "assets" / "console.png", PLUGIN / "hmi" / "console.png")

    staging = args.out / ".staging"
    if staging.exists():
        shutil.rmtree(staging)
    args.out.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(PLUGIN / "build.py"), "--output", str(staging)], check=True)

    produced = sorted(staging.glob("*.tar.gz"))
    if not produced:
        raise SystemExit("build.py produced no archive")
    for archive in produced:
        target = args.out / archive.name
        shutil.move(str(archive), str(target))
        digest_file = archive.with_name(archive.name + ".sha256")
        if digest_file.is_file():
            shutil.move(str(digest_file), str(args.out / digest_file.name))
        print(target, target.stat().st_size)
    shutil.rmtree(staging)


if __name__ == "__main__":
    sys.exit(main())
