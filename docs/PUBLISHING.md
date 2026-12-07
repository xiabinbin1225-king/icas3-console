# 发布到 BetterMEB 商店

车机的商店源来自 `BUILD.json` 的 `app_repository`（实测为
`vw-id-headunit-lab/AGL-Apps-Public`），从 `releases/latest` 读取目录
（`catalog-release.json` / `catalog.tsv` / `catalog-snapshot.tar.gz`）。
插件不在该目录里，商店不会显示，也没有可用的直装入口。

## 需要改动的位置

1. `plugins/bench-console/` —— 本仓库 `plugin/bench-console/` 的内容；
2. `catalog.tsv` —— 追加一行（7 列，制表符分隔）：

```
bench-console	控制台	界面增强	<version>	box	短描述	长描述
```

3. `tools/plugin-release.py` —— 在构建注册表里登记：

```python
args = {
    "http-gateway-patch": [],
    "bench-console": [],
}
```

## 提交流程

```bash
python3 tools/plugin-release.py check-catalog
python3 -B tools/test-plugin-release.py

git checkout -b add-bench-console
git add plugins/bench-console catalog.tsv tools/plugin-release.py
git commit -m "plugins: add bench-console"
git push origin add-bench-console
```

PR 合并后 CI 产出新的 `catalog-vN` Release 与 `packages/bench-console-<version>.tar.gz`。

## 发布后回填

`plugin.json` 里两个字段必须指向真实资产：

- `downloadUrl`：固定提交的 contents 地址；
- `releaseAssetId`：Release 附件的真实 ID。

回填后再提交一次，商店即可安装。

## 本地调试

```bash
python3 tools/build_agent.py --hmi-jar <你的 MIBHMI jar> --jdk <JDK>
python3 tools/build_plugin.py
# 产物：release/bench-console-<version>.tar.gz
```
