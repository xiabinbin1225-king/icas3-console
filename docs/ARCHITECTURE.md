# 架构与实现要点

## 1. Java Attach 注入

车机 HMI 是一个常驻的 Java 8 进程（`de.vw.mib.MIBMain`），启动参数里带
`-Xbootclasspath/a:` 与 `/lge/hmi/jvm/lib/tools.jar`。因此可以在不重启 HMI 的前提下，
用 attach API 把我们的 agent 加载进去：

```java
VirtualMachine vm = VirtualMachine.attach(pid);
vm.loadAgent(agentJar, op + "\n" + replyFile + "\n" + agentJar);
```

`agentmain` 收到三段参数：操作名、回执路径、agent 自身路径（用于定位图标）。

注意：attach 需要与目标 JVM 同用户、同 PID 命名空间，且目标 JVM 的 `tools.jar` 可用。

## 2. 往原厂应用网格注册图标（CIO）

HMI 的网格由「CIO（Content Information Object）」驱动，过滤器名为
`DefaultSimpleGridMenuOrder`。注册步骤：

```java
CioDictionary dict = service(CioDictionary.class);
dict.getCioIntentsByFilter("DefaultSimpleGridMenuOrder");     // 网格就绪检查

AppFrameworkCioFactory.createCio(AppDefinition.EmptyAppDefinition)
    .setCioName("BenchConsoleAction")        // 实例名必须唯一，否则与其它插件抢槽位
    .setCioIntentName("BenchConsoleOpen")    // intent 名
    .register("MenuAction", "GridMenuAction", executor);      // 类名/用法固定，不能改

entry.setCustomTextOfVisualization("控制台");
entry.setCustomDynamicImage(new ResourceLocator(iconUri));
entry.setAvailable(true).setVisible(true);
```

- `register()` 的第一个参数是 **intent 类名**，网格过滤器只认 `MenuAction`；
- `setCioName()` 是**实例名**，改成唯一值才能与其它插件（如红绿灯）共存。

## 3. 页面挂载

点击时执行 `CioExecutor.execute()`，在 HMI 事件线程上创建 View：

```java
Container stage = findNamed(screen, "ScreenAreaStage", 6);   // 需用户已进主界面
View view = new View();
view.init(params, "BenchConsole.View", -1);
view.setController(new DefaultViewController() {
    public boolean consumeTouchEvent(TouchEvent e) {          // 关键：吃掉触摸
        super.consumeTouchEvent(e);
        return view.is_activated();                            // 否则点击穿透到下层
    }
});
stage.setChildren(append(stage.getChildren(), view));
view.init();
view.activate();
```

页面由原生控件拼成：背景 `View` + 输出区 14 个 `TextArea` + 4 个 `Button` + 1 个提示行。

关闭时：`view.deActivate()` → 从 `stage.getChildren()` 移除 → `view.deInit()`，
并把静态引用置空；下次点击时检查 View 是否仍在 stage 里，不在就重建。

## 4. 键盘输入（evdev）

车机没有把按键接到 HMI 的输入服务时，可直接读 Linux 输入设备：

```
/proc/bus/input/devices 中 Handlers 含 kbd 的 eventN
struct input_event { timeval(16) + type(u16) + code(u16) + value(s32) }  // 24 字节
```

`KeyReader` 扫描设备、按 US 布局映射键码（含 Shift、Backspace、Enter），
字符回调经 `ConsoleAgent.later()` 回到 HMI 事件线程刷新提示行。

注意：车机刚启动时 `/dev/input/` 可能还没枚举出来，插件会重试注入但不会重试读键，
需要页面重新打开才会重新扫描设备。

## 5. 为什么不能用普通事务

- **写固件**：受 manifest 签名与 dm-verity 保护，改一个字节都会导致校验失败；
- **写 `CioName` 相同的插件**：会互相把图标挤掉；
- **发送触摸但不在 controller 里消费**：事件穿透到下层的原厂界面。

## 6. 生命周期

`run.sh`（BetterMEB daemon 入口）：

1. 循环 attach（每 5 秒，最多 5 分钟），成功后写 `$PLUGIN_TMP_DIR/ready`；
2. 每 30 秒检查一次 `owned && grid`，HMI 重启导致入口丢失时重新注入；
3. `cleanup.sh` 注销 CIO、关闭页面、写 `cleanup.status`（`CLEAN` 或 `FAILED: ...`）。
