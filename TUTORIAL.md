# 使用教程 · 《白银之城》人物模型提取器

适用：Windows x64 · 《白银之城》国服 1.0.0.31（客户端 1.0.0.0）。
本工具只读解析本机游戏文件，**不会修改游戏**。

---

## 0. 准备

| 需要 | 说明 |
|---|---|
| 《白银之城》本机已安装 | 国服，路径形如 `…\SilverPalaceLauncherCN\Silver Palace\SilverPalace`（该目录下应有 `Content` 与 `Saved`）。默认会自动探测常见安装路径，也可以手动指定。 |
| .NET 10 运行时 | `dist\run_cli.cmd` / `run_gui.cmd` 用 `dotnet spe-cli.dll` 运行。终端输入 `dotnet --info` 能看到 `10.x` 即可。 |
| Python 3.13 + Tk | 只有 **图形界面** 需要。终端输入 `py -3.13 --version`；Windows 官方 Python 自带 tkinter。 |
| Blender 4.4.3（可选） | 只有重新渲染预览 / 合成「全貌」3D 模型时需要。 |

> **仓库版说明**：本仓库包含代码、文档、预览图与预编译 `dist/`；**不包含**从游戏导出的
> `output/`（约 1.85 GB）和 `showcase/composites/`（约 777 MB）。第一次使用先按下面「一」或「二」导出。
> `research/` 里是开发用第三方源码（CUE4Parse）与验证脚本，普通使用不需要改它。

获取代码：

```powershell
git clone https://github.com/Wrhyija1379/SilverPalaceExtractor.git
cd SilverPalaceExtractor
```

没有 git 的话，在 GitHub 页面点 **Code → Download ZIP** 解压即可。

---

## 一、图形界面（推荐，3 步）

1. 双击 **`dist\run_gui.cmd`**。
2. 看窗口顶部两行：
   - **游戏目录**：留空会自动探测；探测不到就点右侧「浏览…」选到 `…\Silver Palace\SilverPalace`。
   - **输出目录**：默认是 `output`（工具根目录下），可改。
   点击 **「① 读取角色列表」**，等 3–8 秒（第一次扫描资源略慢）——列表会出现 16 个角色，默认已**全选**。
3. 选好角色（Ctrl / Shift 多选；也可点「全选」），点击 **「② 导出所选角色」**。
   等日志显示每个角色的完成信息，弹窗「导出完成」。

默认勾选「同时导出武器 / 手套等 Weapon 部件」「导出完成后打开输出目录」。
导出过程中不要关闭窗口；全部 16 个角色在本机约 **83 秒**。

输出结构（每个角色一个文件夹）：

```text
output/
└─ Skink/
   ├─ meshes/       SK_SkinkDefault_C_Body01.glb 等 7 个 GLB（带骨骼/蒙皮/贴图）
   ├─ textures/     61 张 PNG（调试/参考用，GLB 里已内嵌贴图）
   ├─ materials/    材质参数 JSON
   └─ manifest.json 本次导出的清单（文件名/大小/源路径）
```

全部 16 个角色 = **81 个 GLB + 829 张 PNG + 239 个材质 JSON**，约 1.85 GB。

---

## 二、命令行

在仓库根目录打开 PowerShell：

```powershell
.\dist\run_cli.cmd doctor                  # 自检：游戏目录/密钥/资源/角色数（应显示 16 个角色）
.\dist\run_cli.cmd list                    # 列出 16 个角色 + 各自部件数
.\dist\run_cli.cmd parts Skink             # 看 Skink 的 7 个部件（Body/Hair/Hat/Face/Dart...）
.\dist\run_cli.cmd export Skink --out output             # 导出一个角色
.\dist\run_cli.cmd export-all --out output               # 全量导出 16 个（约 83 秒）
.\dist\run_cli.cmd find Bentham            # 诊断：列出资源中路径含 Bentham 的包
```

常用选项（放在命令后）：

| 选项 | 作用 |
|---|---|
| `--game <路径>` | 手动指定游戏目录（可指向 `SilverPalace` / 上一层 `Silver Palace` / `Content\Paks`，会自动规范化） |
| `--keys <路径>` | AES 密钥 JSON，默认用 `dist\keys.json` |
| `--kind all\|role\|weapon` | 全部 / 只有角色本体（Body、Face、Hair…）/ 只有武器 |
| `--search <词>` | `list`、`export-all` 按角色名过滤 |
| `--json` | `list` / `parts` / `export` 输出 JSON（给程序读的） |

`dist\run_cli.cmd` 等价于 `dotnet dist\spe-cli.dll`。也可以 `cd dist` 后用 `run_cli.cmd`。

---

## 三、模型怎么用（Blender）

- `.glb` 是 **glTF 2.0**，自带骨骼、蒙皮权重、基础 PBR 材质和内嵌贴图。
  Blender 4.x：`File → Import → glTF 2.0`。
- **每个部件是独立的 GLB，各自带同一角色的骨架**。想让角色完整，请把同一角色
  `meshes/` 下多个 GLB 都导入同一个 Blender 场景（位置会自动对齐——它们的坐标/骨架一致）。
  也可以只导一个部件看细节。
- 角色导出时是 A/T 姿势（没有动画）；没有导出动画、物理或特效。
- 材质由 CUE4Parse 通用 glTF 还原得到，和游戏最终 Shader 会有些差异：
  描边、自发光层、透明叠加、风中动态等不保证一致。贴图是近似 PBR（BASECOLOR/NORMAL/ORM 等）；解包出的
  `textures/` 和 `materials/` 可做进一步调整。
- 如果导入后觉得太大/太小：直接选中全部物体缩放即可；导出保留原游戏单位。

---

## 四、角色展示页面（浏览器里旋转 3D）

先把 `output/` 全量导出好（见一/二），然后：

```powershell
.\start_showcase.cmd
```

→ 浏览器打开 `http://127.0.0.1:8090/showcase/`。
（也可以 `py -3.13 showcase\serve_showcase.py`；端口被占用会自动顺延，以控制台 URL 为准。）

- 首页：16 张角色画廊，可搜索角色名 / 部件名。
- 点卡片进入 3D 查看器：拖动旋转、滚轮缩放、右键拖动平移；右侧切换该角色**全部原始部件**、查看数据、下载 GLB。
- **必须**用 `start_showcase.cmd` 的本地 HTTP 服务（不能直接双击 index.html，浏览器会拦截 fetch）。
- 仓库里带了 Blender 渲染的 16 张预览图；查看器默认先载入角色的 `Body01`（单部件）。
  想看「✦ 全貌预览」（默认就是完整角色）需本机有 Blender，再运行（约 2 分钟）：

```powershell
cd showcase\tools
py -3.13 build_data.py
py -3.13 build_composites.py        # Blender 合并预览部件 → showcase\composites\<名>.glb
py -3.13 build_data.py              # 回填 composite 字段
```

Blender 不在默认路径时先设环境变量：`set BLENDER_EXE=D:\path\to\blender.exe`。
更详细的展示页说明 / CDP 验证方法见 [`showcase/README.md`](showcase/README.md)。

---

## 五、常见问题

| 问题 | 解决 |
|---|---|
| 找不到游戏目录 | 用 `--game "D:\...\SilverPalace"`，或 GUI 里浏览选择。路径必须指向含 `Content`、`Saved` 的 `SilverPalace` 目录。 |
| 报 .NET / dotnet 找不到 | 装 .NET 10 运行时；`run_cli.cmd` 内部就是 `dotnet spe-cli.dll`。 |
| `doctor`/`list` 显示 0 个角色或密钥错误 | 游戏更新后密钥/格式可能变了：更新 `dist\keys.json`（来源见 README「致谢」）或升级 CUE4Parse；旧版资源不用删。 |
| 为什么 Bentham / Guna / Rex 的模型没有头？ | 1.0.0.31 挂载资源里这 3 位**只有** `SK_<名>Default_C_Body01` 一个骨骼网格，全库检索没有 Face/Hair。不是导出失败。Gratia、Grimm 虽然也只有 Body 包，但头部在 Body 网格内，是完整的。 |
| 为什么同一个角色有多个 Hair / Face / State01_Body？ | 是游戏里的不同变体/状态部件；都在列表里，可分别查看。 |
| 导出哪个角色有哪些文件 | 看 `output/<角色>/manifest.json`，或 `parts <角色>`。 |
| Blender 里材质不对/没描边 | 通用 glTF 近似，见「三」；需要完美还原得自行改材质。 |
| 展示页打不开 / 一直加载失败 | 确认用 `start_showcase.cmd` 启动、URL 是 `http://127.0.0.1:8090/showcase/`；先全量导出 `output`；F12 看 404 哪个文件。 |
| 占空间太大 | `output/`（1.85 GB）+ 预览图可保留；`showcase\composites` 可删（再重建）。只想导一两个角色就 `export <名> --out output`。 |

---

## 六、当前验证过什么

- 导出：16/16 角色，81 GLB / 829 PNG / 239 材质 JSON，0 失败（本机 Windows，国服 1.0.0.31）。
- 81 个 GLB 的 glTF 结构检查通过；全部 16 位做过 Blender 无头预览渲染 + Chrome WebGL 全貌加载。
- 详细记录见 [`docs/VALIDATION.md`](docs/VALIDATION.md)，项目背景见 [`README.md`](README.md)。

## 七、声明

非官方爱好者工具，与 Silver Studio / Elementa 无关联。游戏模型/贴图版权归原权利人，
请仅用于个人学习、研究与二创欣赏，遵守游戏条款与当地法律，**不要二次分发游戏资源**。
本仓库不包含从游戏导出的模型与贴图；`output/` 请在本机自行生成。
