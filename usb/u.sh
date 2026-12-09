#!/bin/sh
# 卸载控制台插件：注销菜单项、关闭页面、结束守护进程、删除文件。
set -eu
[ "$(id -u)" = 0 ] || { echo "ERROR 需要 root 权限"; exit 1; }
DEST=/data/bench-console

if [ -x "$DEST/hmi/load.sh" ]; then
    sh "$DEST/hmi/load.sh" cleanup 2>/dev/null || true
fi
for p in /proc/[0-9]*; do
    pid=${p##*/}
    cwd=$(readlink "$p/cwd" 2>/dev/null || true)
    case "$cwd" in
        /data/bench-console*) kill "$pid" 2>/dev/null || true ;;
    esac
done
sleep 1
rm -rf "$DEST" /tmp/bc-tmp /tmp/bench-console* /tmp/bc-run.log
echo "REMOVED 图标会在下次重启后彻底消失"
