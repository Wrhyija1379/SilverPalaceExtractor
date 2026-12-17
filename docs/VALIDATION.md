# 验证记录 — 2026-12-17

环境：Windows x64；游戏 `D:\downloads\SilverPalaceLauncherCN\Silver Palace\SilverPalace`
（启动器 1.2.8.2416，`Saved\Version\Version.txt` = 1.0.0.31，引擎字符串 Unreal Engine 5.4.1）；
.NET SDK 10.0.100；Python 3.13.14 + Tk 8.6；Blender 4.4.3（`tools\blender\...`）。

## 1. 自检（`spe-cli doctor`）

| 项目 | 结果 |
|---|---|
| 游戏目录自动探测 | `D:\downloads\SilverPalaceLauncherCN\Silver Palace\SilverPalace` |
| AES 密钥 | 649 个（1 个 mainKey + 648 个 dynamicKeys），`config/keys.json` SHA-256 `CF0F3C2370D095A9322BCEE2E3D3A9A0CDCF44A542DDC9872FDE22B734F4B758` |
| 已挂载资源文件（PostMount 后） | 246,361 |
| 可导出角色 | **16**：Alf、Argos、Ashley、Bentham、Cynthia、Firtho、Gratia、Grimm、Guna、Hugin、Lisa、Lorin、Munin、Rex、Rosy、Skink |
| 耗时 | 扫描+把 89 个候选包按真实导出类校验后 `list` 约 5.4 s |

## 2. 单角色完整导出（Skink）

`dist\run_cli.cmd export Skink --out output` → 退出码 0，约 6 秒：

```
[完成] Skink: 7 个 GLB，61 张 PNG，12 个材质 JSON，失败 0 项。
```

- `output/Skink/meshes/`：`SK_SkinkDefault_C_Body01.glb`（22.1 MB）、`…_Hair01.glb`、`…_Hat01.glb`、
  `…_U_Face01.glb`、`…_C_Dart01.glb`、`…01_Dart02.glb`、`…01_Chipcards01.glb`
- `manifest.json`：parts=7，textures=61，materials=12，failures=0

### Blender 4.4.3 无头导入结果

导入 `output/Skink/meshes/*.glb` 全部 7 个文件：

| 部件 | 顶点 | 面 | 骨骼 | 材质槽 |
|---|---:|---:|---:|---:|
| SK_SkinkDefault_C_Body01 | 53,366 | 77,651 | 502 | 5 |
| SK_SkinkDefault_C_Hair01 | 21,811 | 23,955 | 502 | 1 |
| SK_SkinkDefault_C_Hat01 | 1,664 | 2,696 | 18 | 1 |
| SK_SkinkDefault_U_Face01 | 12,313 | 19,991 | 138 | 3 |
| SK_SkinkDefault_C_Dart01 | 13,440 | 19,524 | 502 | 1 |
| SK_SkinkDefault01_Dart02 | 13,440 | 19,524 | 12 | 1 |
| SK_SkinkDefault01_Chipcards01 | 966 | 960 | 2 | 1 |

合计 7 个网格 + 7 套骨架，13 个材质、34 张图片；无导入报错。渲染结果：`docs/preview_skink.png`
（EEVEE，900×1200，深色背景）。Blender 的 glTF 导入器为骨骼显示生成了 7 个 `Icosphere*` 小网格（42 顶点），
不是导出内容的一部分。

## 3. 全角色批量导出（`export-all`，kind=all）

测试输出在 `research/export_all_test`（约 1.85 GB，验证后已从工程删除；数字保留如下）。

- 第一次运行：16 个角色里 14 个完成，发现 3 个问题并修复（见 §4）。
- 修复后重跑受影响角色（Hugin、Munin、Alf）及最终 manifest 汇总：

| 角色 | GLB | PNG | 材质 JSON |
|---|---:|---:|---:|
| Alf | 6 | 74 | 21 |
| Argos | 3 | 37 | 11 |
| Ashley | 6 | 72 | 19 |
| Bentham | 1 | 26 | 6 |
| Cynthia | 9 | 83 | 22 |
| Firtho | 3 | 55 | 14 |
| Gratia | 1 | 42 | 10 |
| Grimm | 1 | 16 | 3 |
| Guna | 1 | 21 | 3 |
| Hugin | 12 | 71 | 30 |
| Lisa | 3 | 36 | 8 |
| Lorin | 6 | 56 | 23 |
| Munin | 17 | 91 | 35 |
| Rex | 1 | 24 | 3 |
| Rosy | 4 | 64 | 19 |
| Skink | 7 | 61 | 12 |
| **合计** | **81** | **829** | **239** |

**16/16 个角色，81 个 GLB，829 张 PNG，239 个材质 JSON，failures=0，总大小约 1,846 MB。**

对全部 81 个 GLB 做结构校验（magic=glTF、version=2、文件长度一致、有 mesh、有 skin）：
**81/81 通过**；最大骨骼数 511（Hugin/Munin 的较大骨架）。

## 4. 验证中发现并修复的问题

1. **挂载文件列表有重复路径**（Hugin 的 Body01；Munin 的 Body01/Face01/Hair01/Hair02/Hat01/State01_Body01 各出现 2 次，
   字符串完全相同）→ `GetCharacters` 用 `HashSet<string>(OrdinalIgnoreCase)` 去重；否则
   `ToDictionary` 抛 “An item with the same key has already been added”（第一次 export-all 的 Hugin/Munin 失败原因）。
2. **`SK_AlfDefault_C.uasset` 其实是 AnimBlueprintGeneratedClass**，不是骨骼网格 → 在列角色时对候选包真实加载并确认含
   `USkeletalMesh` 才纳入（Alf 从 7 个候选变成 6 个有效部件，不再出现 “资源包里没有 USkeletalMesh”）。
3. **GLB 结果与部件对不上**（第一次 `export Skink` 显示 0 GLB；文件其实已生成在 raw/ 中）→
   `ExportResult.ObjectPath` 是“去掉 `.uasset` 的包路径 + `.` + Mesh 名”，修正映射后正确归位。
4. GUI 冒烟测试（加载列表 16 个、自动选中全部、计数更新）通过；再用 GUI 的“② 导出所选角色”走完整流程导出 Rex（role）：
   成功 1 个角色，manifest 为 1 GLB / 24 PNG / 3 材质 JSON / 0 失败。`--help`、`doctor`、`list`、`parts`、`export` 均验证。
5. 最终用 `dist\spe-cli.dll export Skink --out output` 重新导出（约 10 秒），`output/Skink` 为最终打包版本生成的 7 GLB 示例。

## 5. 未覆盖 / 已知风险

- 最初只对 Skink 的 7 个部件做了 Blender 视觉验证；**2026-12-17 晚已补做 16/16 角色的 Blender 预览渲染 + Chrome WebGL 全貌加载验收**（见 §6）。
- 未导出动画 / 物理资产；材质是 CUE4Parse 的通用 glTF 还原，不等同游戏最终 Shader（描边、透明层、特效等可能有差异）。
- 未支持全部皮肤/时装变体；`Hero` 外（BOSS/NPC/怪物等）不在 GUI 列表。
- 密钥与游戏版本绑定：这次对 1.0.0.31 有效，若游戏大版本更新需要更新 keys / CUE4Parse。


## 6. 角色展示页面（2026-12-17 晚）

全量导出后新增了 `showcase/`：16 位角色画廊 + 浏览器内可旋转 3D 查看器。启动：`start_showcase.cmd`
（`http://127.0.0.1:8090/showcase/`）；说明见 `showcase/README.md`。

### 全量导出复跑

- `dist\spe-cli.dll export-all --out output`：**83 秒，16/16 成功**，0 failures。
- `output/` 共 **1,846.2 MB**：**81 GLB + 829 PNG + 239 材质 JSON**，1181 个文件。
- 分类（按 Source 路径 `/Role/` `/Weapon/` `/Pet/` `/Prop/`）：**54 角色 / 19 武器 / 4 宠物 / 4 道具**。
  （此前 `Kind` 只按 `/Weapon/` 判断，会把 Cynthia 的 4 个宠物、Hugin 的 3 个道具和 Munin 的 1 个道具误计为角色部件；展示数据的 `kind` 已按源路径分类。）

### 预览渲染 + 合成

- `showcase/tools/render_previews.py`（Blender 4.4.3 无头，EEVEE Next，三点光，900×1200）：**16/16 OK**。
  预览组按时段选取核心角色部件（Body01 / Face01 或可用 U_Face01 / Hair01 / Hat / Fur）：**46 个预览部件**，排除了 State01_Body01、Hair02、额外面部、宠物 / 道具 / 武器。
  对照表：`showcase/logs/preview_contact_sheet.jpg`（16 张均可辨认，Cynthia 不再混入 4 个宠物，Hugin/Munin 不叠加变体）。
- `showcase/tools/build_composites.py`：**16/16 OK**，把预览组部件用 Blender 合成一个 GLB 到
  `showcase/composites/<角色>.glb`，合计 **777 MB**；用于查看器默认「全貌预览」。
  `output/` 原有 81 GLB 未改动；`showcase/` 约 797 MB（含 previews / composites / vendor）。
- 全量导入 Blender 渲染时每个角色 `CHAR_STATS`：例如 Skink 预览组合 4 部件 89,154 顶点 / 124,293 三角面；
  Munin 4 部件 81,933 / 111,705；Cynthia 4 部件 80,415 / 109,984。

### 浏览器（Chrome 无头 / CDP 1440×1100 / WebGL）

- 画廊：16 张角色卡、顶部统计正确（16 / 81 / 829 / 1.05 GiB，1,544,242 顶点，2,126,192 三角面，239 材质）；
  搜索 `skink` → 1 张；搜无匹配项 → 0 张并显示 no-results 提示；无 JS 异常、无 console error。
- 查看器 Skink 默认：**「✦ 全貌预览」`composites/Skink.glb` 加载成功**（`window.__viewerState={ready:true, part:-1}`），
  详情显示 4 预览部件 / 89,154 顶点 / 124,293 三角面 / 36.8 MB；切到 Hair01 → `?c=Skink&p=2` → ready（21,811 顶点 / 23,955 三角面）。
- 全部 16 位「全貌预览」逐个加载：**16/16 ready**，每个 2.4–4.8 秒；无 error。
  逐角色舞台截图与对照表：`showcase/logs/all_viewers/*.png`、`showcase/logs/all_viewers_contact_sheet.jpg`。
- `?c=NopeNoSuch` → 「未找到角色」提示。
- 本地服务：`showcase/serve_showcase.py`，`127.0.0.1:8090`，仅 stdlib；3D 查看器 `vendor/model-viewer.min.js` v4.4.0（Apache-2.0，本地打包，不访问外网）。

### 资源缺口确认（非导出 bug）

Bentham / Guna / Rex 三位的预览和全貌没有头部：全库文件名检索确认其挂载资源中
只有 `SK_<Name>Default_C_Body01` 一个骨骼网格（没有 Face / Hair；其它路径也没有）。
为此给 `spe-cli` 加了 `find <路径片段>` 诊断命令（`GameCatalog.FindPaths`），重建 dist 并验证：
对 `/Hero/Bentham/` 只剩 1 个 SK 网格；整个挂载文件表按名字查也无 Face/Hair。页面数据里为这三位加了 `resourceNote`，
画廊底部、查看器标题下均有说明。Gratia / Grimm 虽然也是 Body01，但头部含在 Body 内、渲染完整。

### 新增/修改文件

- `showcase/`：`index.html`、`viewer.html`、`assets/`、`data/characters.json`、`previews/`(16 PNG)、
  `composites/`(16 GLB)、`vendor/`、`serve_showcase.py`、`tools/`、`README.md`。
- 根目录 `start_showcase.cmd`；根 README 增加展示页入口。
- 源码：`src/SilverPalaceExtractor/GameCatalog.cs` 增加 `FindPaths`；`Cli.cs` 增加 `find` 命令并更新 help；
  `scripts/build.ps1` + `package.ps1` 重建 dist（0 错误，52 entries）。
- 文档：`showcase/README.md`（表 + 重建步骤 + 验证）。
