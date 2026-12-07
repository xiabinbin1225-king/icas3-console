"""Compile the console agent and the attach launcher.

The agent links against the head unit's own HMI classes, so a copy of
`MIBHMI-STD-HCN*-bin.jar` from *your* firmware is required at build time.
No vendor JAR is stored in this repository or in the produced release.
"""
import argparse
import hashlib
import os
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ["ConsoleAgent.java", "ConsolePage.java", "KeyReader.java"]
LAUNCHER = "Launcher.java"


def run(command, **kwargs):
    print("+", " ".join(str(part) for part in command), flush=True)
    subprocess.run(command, check=True, **kwargs)


def build_jar(jar, classes, manifest, jdk, extra_classpath):
    tool = Path(jdk) / "bin" / "jar" if jdk else Path("jar")
    tmp = ROOT / "build" / "manifest.mf"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(manifest.encode("utf-8"))
    run([str(tool), "cfm", str(jar), str(tmp), "-C", str(classes), "."])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hmi-jar", type=Path, required=True,
                        help="MIBHMI-STD-HCN*-bin.jar extracted from your own firmware")
    parser.add_argument("--osgi-jar", type=Path,
                        help="/hmi/lib/osgi.jar extracted from the same firmware image")
    parser.add_argument("--jdk", type=Path, help="JDK 17+ home (defaults to PATH)")
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    args = parser.parse_args()

    if not args.hmi_jar.is_file():
        raise SystemExit(f"hmi jar not found: {args.hmi_jar}")
    if args.osgi_jar is not None and not args.osgi_jar.is_file():
        raise SystemExit(f"osgi jar not found: {args.osgi_jar}")
    classpath = str(args.hmi_jar) if args.osgi_jar is None else f"{args.hmi_jar}{os.pathsep}{args.osgi_jar}"

    jdk = args.jdk
    javac = (Path(jdk) / "bin" / "javac") if jdk else Path("javac")

    classes = ROOT / "build" / "classes"
    if classes.exists():
        shutil.rmtree(classes)
    classes.mkdir(parents=True)

    src = ROOT / "src" / "bench" / "console"
    agent_sources = [str(src / name) for name in SOURCES]
    run([str(javac), "--release", "8", "-encoding", "UTF-8", "-nowarn",
         "-cp", classpath, "-d", str(classes), *agent_sources])

    launcher_classes = ROOT / "build" / "launcher"
    if launcher_classes.exists():
        shutil.rmtree(launcher_classes)
    launcher_classes.mkdir(parents=True)
    run([str(javac), "--release", "8", "-encoding", "UTF-8", "-nowarn",
         "-d", str(launcher_classes), str(src / LAUNCHER)])

    args.out.mkdir(parents=True, exist_ok=True)
    agent_jar = args.out / "agent.jar"
    launcher_jar = args.out / "launcher.jar"
    build_jar(agent_jar, classes,
              "Manifest-Version: 1.0\r\nAgent-Class: bench.console.ConsoleAgent\r\n\r\n", jdk, None)
    build_jar(launcher_jar, launcher_classes,
              "Manifest-Version: 1.0\r\nMain-Class: bench.console.Launcher\r\n\r\n", jdk, None)

    result = {
        "agent": {"path": str(agent_jar), "sha256": hashlib.sha256(agent_jar.read_bytes()).hexdigest()},
        "launcher": {"path": str(launcher_jar), "sha256": hashlib.sha256(launcher_jar.read_bytes()).hexdigest()},
    }
    print(json.dumps(result, indent=2))
    if args.out != ROOT / "dist":
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
