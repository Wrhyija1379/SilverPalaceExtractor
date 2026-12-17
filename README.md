# 白银之城 · 人物模型提取器（SilverPalaceExtractor）

面向本机安装的《白银之城》（Silver Palace，PC / UE 5.4）的非官方**人物模型提取软件**：
自动识别角色，把身体、面部、头发、帽子、服装、武器等部件导出成 Blender 可直接打开的
**glTF 2.0（.glb）**，带骨骼、蒙皮权重、基础 PBR 材质和内嵌贴图。

- 图形界面：选角色 → 点导出（Tkinter，中文界面）
- 命令行：`list` / `parts` / `export` / `export-all` / `doctor` / `find`（诊断）
- 本机已用 16 个可操控角色验证，完整导出 Skink 的 7 个部件并成功导入 Blender 4.4.3 渲染
- **已全量导出 16 位角色 + 角色展示页面**：双击 [`start_showcase.cmd`](start_showcase.cmd) → 画廊 + 可旋转 3D 查看器（见 [`showcase/README.md`](showcase/README.md)）

**→ 第一次使用看这里：[使用教程 TUTORIAL.md](TUTORIAL.md)**（准备环境 → 图形界面 3 步 → CLI → 展示页面 → 常见问题）

> **仓库版说明**：本仓库只含代码、文档、预览图与预编译 `dist/`。**不含**从游戏导出的 `output/`（约 1.85 GB）
> 和 `showcase/composites/`（约 777 MB）。第一次使用请按 [TUTORIAL.md](TUTORIAL.md) 在本地导出。

![Skink 全角色预览（Body + Hair + Hat + Face + 武器）](docs/preview_skink.png)

> 上图：用本工具导出的 Skink 7 个 GLB，经 Blender 4.4.3 导入后的实际渲染 > 由 EEVEE 生成。材质为 CUE4Parse 的 glTF 近似还原。

> **角色展示页面**：[showcase/](showcase/) 里有全部 16 位角色的画廊与本地 3D 查看器
> （`output/` 已导出 81 个 GLB / 829 张 PNG / 239 个材质 JSON，0 失败）。启动方式：
> 双击 [`start_showcase.cmd`](start_showcase.cmd) 或运行 `py -3.13 showcase\serve_showcase.py`，
> 然后打开 `http://127.0.0.1:8090/showcase/`。详细说明见 [`showcase/README.md`](showcase/README.md)。

---

## 快速开始

### 图形界面（推荐）

1. 双击 [`dist\run_gui.cmd`](dist/run_gui.cmd)
2. 程序自动探测游戏目录（`…\Silver Palace\SilverPalace`），也可手动浏览选择
3. 点击 **① 读取角色列表**
4. 在列表里选择一个或多个角色（Ctrl / Shift 多选）
5. 点击 **② 导出所选角色**，等待日志完成，输出目录会自动打开

> 环境依赖：Windows 10/11 x64、.NET 10 运行时（本机已装 .NET 10 SDK）、Python 3.13 + Tk（本机 `py -3.13` 已自带）。
> 该 GUI 是本地脚本，不联网；导出全部由同目录的 `spe-cli.dll` 完成。

### 命令行

在 `dist\` 下执行（或直接 `dotnet dist\spe-cli.dll …`）：

```powershell
run_cli.cmd list                           # 列出 16 个角色
run_cli.cmd parts Skink                    # 查看 Skink 的 7 个部件
run_cli.cmd export Skink --out ..\output   # 导出 Skink（角色部件 + 武器）
run_cli.cmd export Munin --out ..\output --kind role   # 只导出角色本体部件
run_cli.cmd export-all --out ..\output     # 批量导出全部角色
run_cli.cmd doctor                         # 自检：路径、密钥、挂载资源、角色数量
run_cli.cmd find Bentham                   # 诊断：列出资源中路径包含 Bentham 的包
```

常用选项：

| 选项 | 说明 |
|---|---|
| `--game <路径>` | 游戏资源目录。可指向 `…\Silver Palace\SilverPalace`（含 `Content`/`Saved`），也可指向上层 `Silver Palace` 或 `Content\Paks`，会自动规范化 |
| `--keys <路径>` | AES 密钥 JSON；默认用程序同目录的 `keys.json` |
| `--kind all\|role\|weapon` | 导出全部 / 仅角色部件（Body、Face、Hair、…）/ 仅 Weapon 部件 |
| `--search <词>` | `list`、`export-all` 按角色名过滤 |
| `--json` | `list` / `parts` / `export` 输出 JSON（GUI 使用） |

未指定 `--game` 时，依次尝试：`SILVER_PALACE_GAME` 环境变量 → GUI 保存的设置
（`%APPDATA%\SilverPalaceExtractor\settings.json`）→ 自动探测各磁盘常见安装路径。

---

## 输出结构

```text
output/
└─ Skink/
   ├─ meshes/
   │  ├─ SK_SkinkDefault_C_Body01.glb          (22.1 MB, 53,366 顶点, 502 根骨骼)
   │  ├─ SK_SkinkDefault_C_Hair01.glb
   │  ├─ SK_SkinkDefault_C_Hat01.glb
   │  ├─ SK_SkinkDefault_U_Face01.glb
   │  ├─ SK_SkinkDefault_C_Dart01.glb
   │  ├─ SK_SkinkDefault01_Dart02.glb
   │  └─ SK_SkinkDefault01_Chipcards01.glb
   ├─ textures/       61 张 PNG（glTF 内嵌贴图的副本，含 Mask / MRA 等额外贴图）
   ├─ materials/      12 个原始材质参数 JSON
   ├─ manifest.json   清单：来源资源包、GLB 相对路径、字节数、失败项
   └─ README.txt      结果目录内说明
```

- GLB 内**已内嵌**最终材质用到的贴图与基础 PBR 参数（BaseColor / Normal / ORM 等）——只拷 `.glb` 也能正常显示。
- 身体、面部、头发、帽子、武器是**独立的 GLB**，每个都带同一套骨架；在 Blender 里全部导入即可拼成完整人物（见上方预览）。
- 每次导出同一角色会覆盖其目录（`<输出目录>/<角色名>/`）。

### 在 Blender 中使用

1. `File → Import → glTF 2.0`，选中 `Skink/meshes/` 下的全部 `.glb`（或只需要身体时只选 Body）
2. 各部件自带独立 Armature（骨架名形如 `SK_…_Body01.ao`，502 根骨骼），在 Rest Pose 下位置完全对齐
3. 要只保留一套骨架：保留 Body 的 Armature，把其它网格的 Armature Modifier 指到这套骨架上（顶点组/骨骼名一致），再删除多余骨架；或者直接用 Pose Mode 摆姿势后分别导出

> 导出时没有包含动画（AnimSequence）；只导出模型、骨架、蒙皮和材质。导入后若未显示贴图，请确认使用「材质预览 / Material Preview」或「渲染」视图，而不是实体视图（Solid）。

---

## 已支持 / 当前限制

**已支持**

- 《白银之城》PC 版 UE 5.4 IoStore（`.utoc` / `.ucas` / `.pak`），含 Silver Palace 自定义 pakchunk 加解密
- `SilverPalace/Content/ArtRes/CharRes/Hero/<角色>/…` 下的 `SK_*` 骨骼网格（过滤 `_Physics*`、`_Skeleton` 等非模型资源）
- 角色部件（Body / Face / Hair / Hat / …）与 Weapon 部件（武器 / 手套等）
- 骨骼、蒙皮权重、Morph Target 开关（ExportOptions 默认开）、材质与贴图
- 中文字符角色名无关（用游戏内部资产名：Skink、Munin、Cynthia、Hugin…）

**限制 / 注意**

- 这是社区研究工具，不是官方工具；游戏更新（尤其大版本）后 **AES 密钥/格式可能变化**，此时需更新 `keys.json` 或升级 CUE4Parse
- glTF 材质是 CUE4Parse 的通用还原，不等同于游戏内完整 Shader（描边、自发光、透明叠加、风吹骨骼等效果不会完全一致）
- 不导出动画（AnimSequence）和物理资产（PhysicsAsset）
- 只扫描 `Hero` 下的默认外观，未适配全部时装/皮肤/其它变体；其它 CharRes 分类（BOSS、NPC、怪物）未纳入 GUI 列表，但可扩展
- 各部件为独立 GLB，未在导出阶段合并为单文件
- 首次读取要扫描 24.6 万个已挂载文件（约 1 秒）；实际导出一个角色约 5–15 秒

---

## 工作原理（技术栈）

| 环节 | 实现 |
|---|---|
| 引擎读取 | 开源 [CUE4Parse](https://github.com/FabianFG/CUE4Parse)（本机 `research/CUE4Parse/CUE4Parse-cdfa8a2`，Apache-2.0）+ `CUE4Parse-Conversion` |
| 游戏版本枚举 | `EGame.GAME_SilverPalace`（UE 5.4 + Silver Palace 补丁；对应 FModel dev `394a2445` / CUE4Parse `cdfa8a2` 的 Silver Palace 适配） |
| 解密 | 主密钥 + 648 个动态 GUID 密钥（社区公开，见下）；`SubmitKey` 后 `PostMount` 挂载 |
| 资源发现 | 遍历 `Provider.Files`，匹配 `…/CharRes/Hero/<角色>/…/SK_*.uasset` |
| 导出 | `ExportSession` + `ExportOptions(meshFormat: Gltf2, textureFormat: Png, exportMaterials: true, …)` → 分拣到 `meshes/ textures/ materials/` 并写 `manifest.json` |
| 界面 | `src/gui/sp_extract_gui.py`（Python 3.13 + Tkinter），调用 CLI 的 `list --json` / `export` |

更多实现细节、重建步骤与升级密钥的方法见 [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md)。

---

## 密钥来源 / 免责声明

- 本机游戏：`D:\downloads\SilverPalaceLauncherCN\Silver Palace\SilverPalace`（启动器 1.2.8.2416，`Saved\Version\Version.txt` 为 1.0.0.31）
- 当前 `config/keys.json`（并复制到 `dist/keys.json`）来自公开仓库 **[formagGinoo/silverpalace-keys](https://github.com/formagGinoo/silverpalace-keys)**（`global/keys.json`，`mainKey` + 648 个 `dynamicKeys`）；其说明对应的游戏构建为 1.0.1.3，但本机 1.0.0.31 已验证可正确挂载并导出。
- 另一份交叉参考：**[BaiNingBing673/silver-palace-keys](https://github.com/BaiNingBing673/silver-palace-keys)**（README 中说明了 `GAME_SilverPalace` 的 FModel 用法与角色网格路径）
- 仅供**个人学习、研究、互操作与二创**。游戏名称、模型、贴图、代码等版权归其权利人所有；源码与 `dist` **不包含**任何游戏资产；`output/Skink` 只是用本机游戏导出的验证示例（以及 `docs/preview_skink.png` 渲染图），请勿分发这些游戏素材。请遵守游戏用户协议及适用法律。
- 本项目与游戏开发商/发行商（Silver Studio / Elementa）无任何关联或背书。
- 第三方组件及其许可证见 [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md)。

## 本机验证记录（2026-12-17）

- `spe-cli doctor`：挂载 **246,361** 个文件，**16** 个角色：Alf、Argos、Ashley、Bentham、Cynthia、Firtho、Gratia、Grimm、Guna、Hugin、Lisa、Lorin、Munin、Rex、Rosy、Skink
- `spe-cli export Skink --out output`：**7 GLB / 61 PNG / 12 JSON**，0 失败，约 6 秒
- Blender 4.4.3 无头导入 `output/Skink/meshes/*.glb`：7 个网格 + 7 套骨架全部正常，材质 13、图片 34，渲染出完整 Skink（见上图）
- 批量导出验证结果见 [`docs/VALIDATION.md`](docs/VALIDATION.md)

## 目录一览

```text
SilverPalaceExtractor/
├─ dist/                 可直接运行的打包产物（run_gui.cmd、run_cli.cmd、spe-cli.dll、keys.json …）
├─ src/
│  ├─ SilverPalaceExtractor/   C# 核心与 CLI（GameCatalog.cs、Cli.cs、Program.cs）
│  └─ gui/sp_extract_gui.py    Tkinter 图形界面源码（打包时复制到 dist/）
├─ scripts/              build.ps1、package.ps1
├─ config/keys.json      AES 密钥（来自社区公开仓库）
├─ docs/                 预览图、开发说明、验证记录
├─ output/Skink/         本次验证的示例导出结果
├─ research/             开发调研、第三方源码（CUE4Parse 等）与验证脚本
├─ README.md
├─ THIRD-PARTY-NOTICES.md
└─ LICENSE
```
