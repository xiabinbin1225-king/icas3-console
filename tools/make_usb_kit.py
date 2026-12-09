"""Assemble a USB installation kit from the checked-in scripts and built JARs."""
import argparse
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USB = ROOT / "usb"

GUIDE = """最简 U 盘部署（一行命令）
=========================

1. U 盘根目录放入本包内容：

     s.sh
     u.sh
     b/            （程序目录，含 jar，别改名）

2. 车机开机、进入主界面，插上 U 盘。

3. 在车机控制台里执行：

     sh /tmp/swdlusb/s.sh

   看到 READY 就成功了，然后去应用网格点「控制台」。
   挂载点不同时可用通配符：sh /media/*/s.sh

卸载：

     sh /tmp/swdlusb/u.sh

说明：
- 目录 b/ 里是程序和两个 jar，不要改名或移动。
- 纯运行时注入，不修改固件；每次车机重启后需重跑一次 s.sh。
- 需要车机已进入主界面（点过「使用离线账号」），否则会等 5 分钟后超时。
- 与「红绿灯」等插件可共存。
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=ROOT / "dist", help="directory with agent.jar / launcher.jar")
    parser.add_argument("--out", type=Path, default=ROOT / "icas3-usb-min.zip")
    args = parser.parse_args()

    for name in ("agent.jar", "launcher.jar"):
        if not (args.dist / name).is_file():
            raise SystemExit(f"missing {name} in {args.dist}; run tools/build_agent.py first")

    with tempfile.TemporaryDirectory(prefix="usb-kit-") as temporary:
        stage = Path(temporary) / "kit"
        (stage / "b" / "hmi").mkdir(parents=True)
        shutil.copyfile(USB / "s.sh", stage / "s.sh")
        shutil.copyfile(USB / "u.sh", stage / "u.sh")
        shutil.copyfile(ROOT / "plugin" / "bench-console" / "run.sh", stage / "b" / "run.sh")
        shutil.copyfile(ROOT / "plugin" / "bench-console" / "cleanup.sh", stage / "b" / "cleanup.sh")
        shutil.copyfile(ROOT / "plugin" / "bench-console" / "hmi" / "load.sh", stage / "b" / "hmi" / "load.sh")
        shutil.copyfile(ROOT / "plugin" / "bench-console" / "hmi" / "console.png", stage / "b" / "hmi" / "console.png")
        shutil.copyfile(args.dist / "agent.jar", stage / "b" / "hmi" / "agent.jar")
        shutil.copyfile(args.dist / "launcher.jar", stage / "b" / "hmi" / "launcher.jar")
        (stage / "读我.txt").write_text(GUIDE, encoding="utf-8")

        if args.out.exists():
            args.out.unlink()
        with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as archive:
            for root, _dirs, names in os.walk(stage):
                for name in sorted(names):
                    full = Path(root) / name
                    rel = full.relative_to(stage).as_posix()
                    info = zipfile.ZipInfo(rel, date_time=(2026, 1, 1, 0, 0, 0))
                    info.external_attr = (0o755 if rel.endswith(".sh") else 0o644) << 16
                    archive.writestr(info, full.read_bytes())

    print(f"{args.out}  {args.out.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
