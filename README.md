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

应用界面

![应用界面](docs/images/note.png)

## 已验证环境

| 项目 | 值 |
|---|---|
| 车型/主机 | 一汽大众 ID4c.3001 |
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

## 限制

- 仅支持 evdev 键盘（USB 键盘）；车机无实体键盘时只能点页面上的固定命令按钮。
- 页面是行式终端：14 行输出，无历史、无补全，`vim`/`top` 等交互程序不可用。
- 与某些同样占用 `MenuAction` 插槽的插件可能冲突；本项目使用独立 `CioName` 规避。
- 每次车机重启后注入失效，需要重新启动插件（或由 BetterMEB 自启）。

## 许可

自编代码采用 MIT，见 [LICENSE](LICENSE)。车机固件、厂商接口与图标版权归各自权利人，
本项目不授予任何相关权利。
