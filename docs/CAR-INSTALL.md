# 车机安装与排查

## 前置条件

- 车机已开放 root SSH（本项目不提供任何提权手段）；
- HMI 已运行并进入过主界面（`ScreenAreaStage` 只有在主界面存在）；
- BetterMEB 存在时可走插件方式，否则用 SSH 方式。

## 方式一：SSH 手动安装（不依赖 BetterMEB）

```sh
# 1. 上传
scp bench-console-<version>.tar.gz root@<car-ip>:/tmp/

# 2. 解包
ssh root@<car-ip>
mkdir -p /data/bench-console
tar -xzf /tmp/bench-console-<version>.tar.gz -C /data/bench-console --strip-components=1
chmod +x /data/bench-console/*.sh /data/bench-console/hmi/*.sh

# 3. 启动（常驻，HMI 重启后自动补注入）
cd /data/bench-console
PLUGIN_DIR=/data/bench-console PLUGIN_TMP_DIR=/tmp/bc-tmp \
  setsid sh run.sh </dev/null >/tmp/bc-run.log 2>&1 &

# 4. 验证
sh /data/bench-console/hmi/load.sh status
# 期望：STATUS owned=true grid=true
```

一次性注入（不常驻）：`sh /data/bench-console/hmi/load.sh install`

## 方式二：BetterMEB 本地安装

商店接口：`POST /api/v1/plugins/install`，**必须是 `multipart/form-data`**
（JSON 方式只接受 `source="repository"`）。

```sh
curl -F "file=@bench-console-<version>.tar.gz" \
     -F "plugin_id=bench-console" -F "version=<version>" \
     -F "mode=install" -F "start_after=true" \
     http://127.0.0.1:8080/api/v1/plugins/install
```

也可以在 BetterMEB Web 控制台的「应用商店 → 本地安装」里上传同一个包。

`update in progress` 表示 BetterMEB 正在自我更新，等它结束后重试。

## 卸载

BetterMEB：商店里卸载。SSH：

```sh
sh /data/bench-console/hmi/load.sh cleanup     # 注销图标、关闭页面
rm -rf /data/bench-console /tmp/bc-tmp /tmp/bench-console*
```

## 排查表

| 现象 | 检查 |
|---|---|
| `NO_HMI_PID` | HMI 未启动，等 1–3 分钟后重试 |
| `START_TIMEOUT` | 车机未进主界面；点过「使用离线账号」后再试 |
| `MISSING_TOOLS_JAR` | 该机型 `/lge/hmi/jvm/lib/tools.jar` 缺失，不可用 attach |
| 图标在、点击无反应 | `/tmp/bench-console.log` 里找 `PAGE_ERROR` |
| 点击穿透到下层 | View 控制器没有实现 `consumeTouchEvent` 返回 `true` 的语义 |
| 键盘无回显 | `cat /proc/bus/input/devices` 需出现 `Handlers=... kbd eventN`；刚开机 USB 尚未枚举时等待几分钟后重开页面 |
| 图标被别的插件挤掉 | 检查是否有其它插件用了相同的 `CioName` |

## 日志

```
/tmp/bench-console.log          agent 日志（每次启动清空）
/tmp/bench-console-attach.log   attach 过程中的 java 输出
/tmp/bc-run.log                 run.sh 守护进程输出
```
