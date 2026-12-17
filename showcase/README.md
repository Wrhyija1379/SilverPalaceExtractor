# 白银之城 · 角色模型展示

由 [SilverPalaceExtractor](../README.md) 全量导出的 **16 位角色 / 81 个 GLB** 组成的本地角色档案：
画廊 + 可旋转缩放的原生 3D 查看器。全部资源来自本机《白银之城》1.0.0.31。

> **仓库版说明**：仓库带了 `previews/`（16 张预览）与数据，但**没有** `output/` 和 `composites/`（体积大）。
> 先按 [TUTORIAL.md](../TUTORIAL.md) 的「一 / 二」导出 `output/`，再运行 `start_showcase.cmd`；
> 想启用默认「全貌预览」按「四」运行 `build_composites.py`（需要 Blender）。

![角色画廊](../docs/showcase_gallery.png)

![Skink 全貌 3D 查看](../docs/showcase_viewer.png)

## 启动

双击 [`..\start_showcase.cmd`](../start_showcase.cmd)，或：

```powershell
cd "E:\programs\vibe coding\SilverPalaceExtractor"
py -3.13 showcase\serve_showcase.py
```

→ 浏览器打开 `http://127.0.0.1:8090/showcase/`。

- 只能在 **本地 HTTP 服务**下用（`serve_showcase.py` 已带）；直接双击 `index.html`（`file://`）会因为浏览器安全策略无法 fetch JSON / GLB。
- 默认端口 8090，被占用会自动顺延（以控制台打印的 URL 为准）；`--port 9000 --no-browser` 可用。
- 服务只监听 `127.0.0.1`，不联网。关闭控制台窗口 / Ctrl+C 即停止。
- 运行环境：Python 3.13（仅静态文件服务，用到标准库）；浏览器建议 Chrome / Edge（需 WebGL）。

## 功能

### 画廊 `index.html`

- 16 张角色卡：Blender 渲染的 3:4 预览、部位统计、部位标签。
- 搜索：角色名或部件名（如 `Skink`、`Body`、`Hair`）；无结果有提示。
- 「随机一位」、响应式布局，可切 `随机` 直接进入某位角色的 3D 查看。
- 顶部计数：16 角色 / 81 部件 / 829 贴图 / 1.05 GiB 模型体量；
  1,544,242 顶点 / 2,126,192 三角面 / 239 个材质 JSON。

### 3D 查看器 `viewer.html?c=<角色名>`

- **默认「✦ 全貌预览」**：`composites/<角色>.glb` —— 用 Blender 把该角色的核心预览部件（Body / Face / Hair01 / Hat / Fur）合成为一个 GLB，
  打开就是完整角色，可直接拖动旋转、滚轮缩放、右键拖动平移（自动旋转，可「重置视角」）。
- 右侧 **部件列表**：该角色全部原始独立 GLB（含所有变体、武器、宠物、道具），点击即切换查看；
  面板显示 顶点 / 三角面 / 骨骼 / 材质 / 贴图 / 文件大小，可下载当前 GLB。
- 上下一位角色、随机一位；URL `?c=Skink` / `?c=Skink&p=2` 可直接定位到某位角色 / 某个原始部件。
- 加载进度条与失败提示（`model-viewer` 的 load/error 事件）；加载前用 Blender 渲染图作为 poster。
- 3D 查看器用 **Google model-viewer 4.4.0**（Apache-2.0），文件已随页面打包在 `vendor/`，**不访问外网**；
  许可全文见 `vendor/model-viewer.LICENSE.txt`。

### 页面数据

`data/characters.json`（由 `tools/build_data.py` 扫描 `output/` 的 manifest + GLB 头生成）

| 角色 | 原始 GLB | 角色 / 武器 / 宠物 / 道具 | 预览合成部件数 | 三角面（全部） |
|---|---:|---|---:|---:|
| Alf | 6 | 4 / 2 / 0 / 0 | 4 | 116,822 |
| Argos | 3 | 3 / 0 / 0 / 0 | 3 | 72,465 |
| Ashley | 6 | 4 / 2 / 0 / 0 | 4 | 150,374 |
| Bentham | 1 | 1 / 0 / 0 / 0 | 1 | 74,131 |
| Cynthia | 9 | 4 / 1 / 4 / 0 | 4 | 140,849 |
| Firtho | 3 | 3 / 0 / 0 / 0 | 3 | 72,703 |
| Gratia | 1 | 1 / 0 / 0 / 0 | 1 | 193,025 |
| Grimm | 1 | 1 / 0 / 0 / 0 | 1 | 50,651 |
| Guna | 1 | 1 / 0 / 0 / 0 | 1 | 67,510 |
| Hugin | 12 | 7 / 2 / 0 / 3 | 4 | 275,197 |
| Lisa | 3 | 3 / 0 / 0 / 0 | 3 | 79,558 |
| Lorin | 6 | 5 / 1 / 0 / 0 | 4 | 90,014 |
| Munin | 17 | 8 / 8 / 0 / 1 | 4 | 319,783 |
| Rex | 1 | 1 / 0 / 0 / 0 | 1 | 75,092 |
| Rosy | 4 | 4 / 0 / 0 / 0 | 4 | 183,717 |
| Skink | 7 | 4 / 3 / 0 / 0 | 4 | 164,301 |
| **合计** | **81** | 54 / 19 / 4 / 4 | **46** | **2,126,192** |

> 角色名为游戏内部资源代号（如 Skink、Munin），与中文译名无官方映射。部件按源路径 `/Role/` `/Weapon/` `/Pet/` `/Prop/` 分类（之前的 `kind=weapon` 只按 `/Weapon/` 判断，会把宠物/道具也算成角色，这里已修正）。
>
> **「预览组」选择规则**：每个角色取 `Body01`、`Face01`（没有 C_Face01 时用 `U_Face01` / `U_V2_Face01` 中第一个）、`Hair01`、`Hat*`、`Fur*`；排除 `State01_Body01`、`Hair02`、额外面部、宠物 / 道具 / 武器。全部 81 个原始 GLB 仍然在部件列表里可选。
>
> **`composites/<角色>.glb`** 是 Blender 导出的预览合成件（16 个，共约 777 MB），仅为默认全貌视图而生成，**不是游戏原始文件**；原始 81 个 GLB 在 `output/` 里一个没动。删除 `composites/` 后页面会自动退回显示单个部件（`build_data.py` 重新运行即可）。

## ⚠ 资源提示：Bentham / Guna / Rex 没有头部

这 3 位在 1.0.0.31 挂载资源里**只有 1 个 `SK_<Name>Default_C_Body01` 骨骼网格**。
用 `spe-cli find <名>` 对全库 246,361 个文件检索，没有找到他们的 Face / Hair / 头部网格
（角色目录里只有材质 / 贴图 / 动画；也不在其它路径的 SK_* / Face / Hair 文件里）。

所以预览图、全貌 3D 中这三位是「无头」的 —— 这是**游戏资源本身没有**，不是导出失败或漏选。
查看器里会显示对应说明；Gratia、Grimm 虽然也只有 Body01，但头部在 Body 网格内，是完整的。
（Cynthia 的 4 个宠物、Hugin 的 3 个道具、Munin 的 1 个道具和 8 件武器都不会进入预览合成，只在部件列表里单独查看。）

## 重建 / 开发

前置：已运行 `dist\run_cli.cmd export-all --out output`（本次 16/16 成功，83 秒，
`output/` = 1,846 MB：81 GLB + 829 PNG + 239 材质 JSON；0 失败）。
首次导出后 `showcase/data/characters.json` 可能还没有 preview/composite 字段，按下面顺序跑：

```powershell
cd "E:\programs\vibe coding\SilverPalaceExtractor\showcase\tools"
py -3.13 build_data.py          # 扫 output/ + GLB 头 → data/characters.json（含 preview 标记）
py -3.13 render_previews.py     # Blender 无头渲染 16 张 900×1200 预览 → previews/
py -3.13 build_data.py          # 回填 preview 文件存在标记
py -3.13 build_composites.py    # Blender 合并预览组 → composites/<角色>.glb
py -3.13 build_data.py          # 回填 composite / resourceNote
```

- Blender 路径：默认 `E:\programs\vibe coding\tools\blender\blender-4.4.3-windows-x64\blender.exe`，
  可用环境变量 `BLENDER_EXE` 指定；`--only Skink,Munin` 只重做指定角色，`--resolution 900x1200` 可调。
- `render_previews.py` 用 `blender_render_character.py`（EEVEE Next，3 点光，智能取景的 3:4 人像）；
  `build_composites.py` 用 `blender_export_composite.py`（只导出预览部件，`export_skins=True`，无动画）。
- 改 `data` 后刷新页面即可（服务器带 `Cache-Control: no-cache`，`data/characters.json` 用 `cache:no-store` fetch）。
- 若要直接改页面，只用 `assets/style.css` / `assets/gallery.js` / `assets/viewer.js`，无构建步骤。

### 目录

```text
showcase/
├─ index.html  viewer.html       画廊 / 3D 查看器
├─ assets/                       style.css · gallery.js · viewer.js
├─ data/characters.json          16 角色、81 部件的尺寸 / 顶点 / 骨骼 / 预览标记
├─ previews/                     16 张 Blender 渲染预览 PNG（900×1200）
├─ composites/                   16 个预览合成 GLB（默认全貌视图）
├─ vendor/model-viewer.min.js    Google model-viewer 4.4.0（Apache-2.0，本地打包）
├─ serve_showcase.py             本地静态服务器（stdlib，127.0.0.1:8090）
├─ tools/                        建模数据/渲染/合成/测试脚本
└─ logs/                         截图、CDP 测试日志、对照表
```

### 已做验证（2026-12-17 晚）

- 全量导出：**16/16 成功**，81 GLB / 829 PNG / 239 材质 / 0 失败；`output` 重新生成后 Skink 等与原一致。
- 预览渲染：16/16 成功（Blender 4.4.3 无头；每张 900×1200）；对照表 `logs/preview_contact_sheet.jpg`。
- 合成 GLB：16/16 成功，合计 777 MB；`composites/` + 原 `output/` 共约 2.6 GB。
- Chrome 无头（1440×1100，WebGL 正常）CDP：
  - 画廊：16 张卡、统计数字正确；搜索 `skink` → 1 张；无匹配提示正常。
  - 查看器 Skink：默认「全貌预览」加载成功（`window.__viewerState.ready=true`），
    切到 `Hair01` 成功（`?c=Skink&p=2`），全貌 4 部件 / 89,154 顶点 / 124,293 三角面 / 36.8 MB。
  - 全部 16 位「全貌预览」逐个加载：**16/16 ready**，每个 2.4–4.8 秒，无 error。
  - `?c=NopeNoSuch` → 「未找到角色」提示；无 JS 异常、无 console error。
  - 全部角色的舞台截图 + 对照表：`logs/all_viewers_contact_sheet.jpg`。
- `find` 诊断（新加到 CLI）：确认 Bentham / Guna / Rex 各只有 1 个 Body01 网格；资源说明已写入数据并在页面显示。

### 许可 / 声明

- 本项目代码 MIT（同 extractor）；`vendor/model-viewer.min.js` 为 Apache-2.0（许可证在该目录）。
- 角色模型 / 贴图 / 素材版权归原权利人；本页仅供个人学习、研究与欣赏，**非官方**，与 Silver Studio / Elementa 无关联，请勿商用或二次分发。

> 含全部 16 张卡片的全页截图：[../docs/showcase_gallery_full.png](../docs/showcase_gallery_full.png)。

