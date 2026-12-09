# 车机控制台 / ICAS3 HMI Console

在 MIB3/ICAS3 车机的原厂应用网格里加入一个「控制台」入口，点开是终端页面，
可通过 USB 键盘执行命令并实时看到输入回显。

**不修改固件**：全部是运行时注入，停止插件或重启车机后自动消失。

> 本项目仅包含自编代码。固件、厂商 JAR、图标资源与车辆数据均不随仓库分发。

## 界面

应用网格中的入口（QEMU 台架实拍，车机同版本 HMI）：

![应用网格中的控制台入口](docs/images/menu.png)

原厂应用网格（未注入时）：

![原厂应用网格](docs/images/grid-original.png)

控制台页面（QEMU 台架，输入 `ls /lge` 后的真实输出）：

![控制台页面](docs/images/console.png)

## 下载（免编译）

最新版本见 [Releases](https://github.com/xiabinbin1225-king/icas3-console/releases/latest)：

| 文件 | 用途 |
|---|---|
| `icas3-usb-min.zip` | U 盘一键部署包（已含编译好的 agent，插车机执行 `s.sh` 即可） |
| `bench-console-<version>.tar.gz` | BetterMEB 插件包（Web 控制台「本地安装」上传） |

不想自己编译就用这两个；需要改代码时按下文的「构建」章节自行构建。

## 已验证环境

| 项目 | 值 |
|---|---|
| 车型/主机 | ID.3001 |
| HMI 版本 | HCN1.1.153_ICAS_CHN |
| 车机内核 | Linux 4.14 aarch64 |
| 车机 JVM | `/lge/hmi/jvm`（Java 8 + `lib/tools.jar`） |
| BetterMEB | 3.2.12 |

实测通过：菜单图标注册、页面显示、触摸按钮、USB 键盘（evdev）输入与回显、
关闭后重开、与「红绿灯」插件共存。

## 原理

```
Java Attach ──► HMI JVM ──► CIO 注册 ──► 原厂网格图标
                                   └──► 点击 → 自建 View 挂到 ScreenAreaStage
                                              └──► evdev 读键 → 页面回显 → /bin/sh 执行
```

细节见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

## 快速开始

### 1. 构建

需要 JDK 17+ 和你自己的固件 JAR（`MIBHMI-STD-HCN*-bin.jar`）：

```bash
python3 tools/build_agent.py --hmi-jar /path/to/MIBHMI-STD-HCN1.1.153-bin.jar --jdk /path/to/jdk
python3 tools/build_plugin.py
```

产物：`dist/agent.jar`、`dist/launcher.jar`、`release/bench-console-<version>.tar.gz`。

### 2. 安装到车机

见 [docs/CAR-INSTALL.md](docs/CAR-INSTALL.md)（SSH 手动安装 / BetterMEB 本地安装两种方式）。

### 3. 使用

应用网格 → 「控制台」 → USB 键盘输入命令 → 回车执行。

## 仓库结构

```
src/bench/console/     agent 与 attach 启动器源码
plugin/bench-console/  BetterMEB 插件清单、入口脚本、打包脚本
assets/                网格图标
tools/                 编译与打包工具
docs/                  架构、安装、发布说明
```

## 构建与固件输入

agent 需要链接车机自己的 HMI 类，因此构建时必须提供从**你本人固件**中提取的两个 JAR：

| 文件 | 固件内路径 |
|---|---|
| `MIBHMI-STD-HCN*-bin.jar` | `<HMI 镜像>/hmi/jar/` |
| `osgi.jar` | `<HMI 镜像>/hmi/lib/` |

这两个文件受厂商版权保护，**不随仓库分发**；`.gitignore` 已屏蔽 `*.jar`。

```bash
python3 tools/build_agent.py \
    --hmi-jar MIBHMI-STD-HCN1.1.153-bin.jar \
    --osgi-jar osgi.jar \
    --jdk "$JAVA_HOME"
python3 tools/build_plugin.py
```

产物：`dist/agent.jar`、`dist/launcher.jar`、`release/bench-console-<version>.tar.gz`
（三者都在 `.gitignore` 中，不会进入版本库）。

## CI

`.github/workflows/build.yml` 包含两个 job：

| job | 内容 | 是否需要固件 |
|---|---|---|
| `check` | Python 语法、shell 语法（`sh -n`） | 否，任何 PR 都会跑 |
| `package` | 编译 agent + 打包 tar.gz | 是，**需要仓库 secret `HMI_JAR_B64`**；未配置时自动跳过 |

### 配置 `HMI_JAR_B64`

仓库 → Settings → Secrets and variables → Actions → **New repository secret**，
名称填 `HMI_JAR_B64`，值是这个 jar 的 base64：

```bash
# Linux / macOS
base64 -w0 MIBHMI-STD-HCN1.1.153-bin.jar > hmi.b64

# Windows PowerShell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("MIBHMI-STD-HCN1.1.153-bin.jar")) |
  Set-Content -NoNewline hmi.b64
```

把 `hmi.b64` 的全部内容粘贴为 secret 值。

> ⚠️ secret 不会出现在日志里，但把厂商 JAR 存进 GitHub 依然等于把厂商文件交给第三方托管。
> 动手前请确认你被允许这么做；否则保持 secret 为空，改用本地构建后手动上传 release 产物。

## U 盘部署（最简）

不想配网络和 SSH 时，用 U 盘：

```bash
python3 tools/build_agent.py --hmi-jar <你的 HMI jar> --osgi-jar osgi.jar --jdk "$JAVA_HOME"
python3 tools/make_usb_kit.py --dist dist --out icas3-usb-min.zip
```

把 zip 解压到 U 盘根目录（`s.sh`、`u.sh`、`b/` 三样），插到车机后在其控制台执行：

```sh
sh /tmp/swdlusb/s.sh          # 挂载点已知时
sh /media/*/s.sh              # 挂载点不确定时
```

看到 `READY` 即成功。卸载用 `u.sh`。详见 [usb/README.md](usb/README.md)。

## 限制

- 仅支持 evdev 键盘（USB 键盘）；车机无实体键盘时只能点页面上的固定命令按钮。
- 页面是行式终端：14 行输出，无历史、无补全，`vim`/`top` 等交互程序不可用。
- 与某些同样占用 `MenuAction` 插槽的插件可能冲突；本项目使用独立 `CioName` 规避。
- 每次车机重启后注入失效，需要重新启动插件（或由 BetterMEB 自启）。

## 许可

自编代码采用 MIT，见 [LICENSE](LICENSE)。车机固件、厂商接口与图标版权归各自权利人，
本项目不授予任何相关权利。
