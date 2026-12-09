# 生成 U 盘安装包

把 `usb/` 里的脚本和刚构建好的 jar 打成一个可直接拷进 U 盘的 zip。

## 用法

```bash
# 1. 先构建 agent（需要你自己的固件 JAR）
python3 tools/build_agent.py --hmi-jar MIBHMI-STD-HCN1.1.153-bin.jar --osgi-jar osgi.jar --jdk "$JAVA_HOME"

# 2. 生成 U 盘包
python3 tools/make_usb_kit.py --dist dist --out icas3-usb-min.zip
```

产物结构：

```
icas3-usb-min.zip
  s.sh                 安装
  u.sh                 卸载
  读我.txt
  b/run.sh
  b/cleanup.sh
  b/hmi/load.sh
  b/hmi/agent.jar      ← 来自 --dist，不入库
  b/hmi/launcher.jar   ← 同上
  b/hmi/console.png
```

jar 只存在于生成的 zip 和你自己的 U 盘里，仓库中不含任何 `*.jar`。
