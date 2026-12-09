#!/bin/sh
# 从 U 盘一键安装控制台插件。
#
# U 盘根目录结构：
#   s.sh  u.sh  b/{run.sh,cleanup.sh,hmi/{load.sh,agent.jar,launcher.jar,console.png}}
#
# 车机控制台里执行（挂载点已知时）：
#   sh /tmp/swdlusb/s.sh
# 不确定挂载点时：
#   sh /media/*/s.sh
set -eu

[ "$(id -u)" = 0 ] || { echo "ERROR 需要 root 权限"; exit 1; }

SRC=$(CDPATH='' cd "$(dirname "$0")" && pwd -P)
PKG="$SRC/b"
DEST=/data/bench-console

[ -f "$PKG/hmi/agent.jar" ] || { echo "ERROR 缺少 $PKG/hmi/agent.jar（jar 需先在电脑上用 tools/make_usb_kit.py 生成）"; exit 1; }
[ -x /lge/hmi/jvm/bin/java ] || { echo "ERROR 没有 /lge/hmi/jvm/bin/java，机型不匹配"; exit 1; }
[ -r /lge/hmi/jvm/lib/tools.jar ] || { echo "ERROR 没有 tools.jar，无法 attach"; exit 1; }

echo "== 复制到 $DEST =="
mkdir -p "$DEST/hmi"
cp "$PKG/run.sh" "$PKG/cleanup.sh" "$DEST"/
cp "$PKG/hmi/load.sh" "$PKG/hmi/agent.jar" "$PKG/hmi/launcher.jar" "$PKG/hmi/console.png" "$DEST/hmi"/
chmod 755 "$DEST"/*.sh "$DEST"/hmi/*.sh
chmod 644 "$DEST"/hmi/*.jar "$DEST"/hmi/*.png

echo "== 启动（最多等 5 分钟，需车机已进入主界面）=="
rm -rf /tmp/bc-tmp
PLUGIN_DIR="$DEST" PLUGIN_TMP_DIR=/tmp/bc-tmp sh "$DEST/run.sh" &
runner=$!
i=0
while [ "$i" -lt 60 ]; do
    if [ -s /tmp/bc-tmp/ready ]; then
        echo "READY: $(cat /tmp/bc-tmp/ready)"
        echo "打开应用网格，点「控制台」。"
        exit 0
    fi
    sleep 5
    i=$((i + 1))
done

echo "TIMEOUT 未能在 5 分钟内注册菜单。请确认："
echo "  1) 车机已进入主界面（点过「使用离线账号」）"
echo "  2) 稍后重试：sh /data/bench-console/hmi/load.sh install"
kill "$runner" 2>/dev/null || true
exit 1
