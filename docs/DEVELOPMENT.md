# 开发说明 / Architecture

## 1. 总览

```text
┌─────────────────────────────┐      双击      ┌──────────────────────────────┐
│ dist/run_gui.cmd            │ ────────────▶ │ sp_extract_gui.py (Tkinter)   │
└─────────────────────────────┘               └──────────────┬───────────────┘
                                                              │ subprocess
                                              list --json / export <name> --out …
                                                              ▼
┌─────────────────────────────┐     ┌───────────────────────────────────────────┐
│ config/keys.json -> dist/   │     │ spe-cli.dll (.NET 10)                     │
│ mainKey + 648 dynamicKeys   │     │  Cli.cs → GameCatalog.cs → CUE4Parse       │
└─────────────────────────────┘     └───────────────────┬───────────────────────┘
                                                        │ DefaultFileProvider(GAME_SilverPalace)
                                                        ▼
                                      UE 5.4 IoStore (.utoc/.ucas/.pak，Silver Palace 自定义加密)
```

- **`src/SilverPalaceExtractor/GameCatalog.cs`**：核心库。打开 provider、提交密钥、挂载容器、
  发现角色、加载 `USkeletalMesh`、用 `ExportSession(EMeshFormat.Gltf2)` 导出，并把结果整理成
  `<角色>/{meshes,textures,materials,manifest.json,README.txt}`。
- **`src/SilverPalaceExtractor/Cli.cs`**：命令行（list / parts / export / export-all / doctor）、
  参数解析、`GameLocator`（环境变量 → 已保存设置 → 自动探测各盘常见路径）。
- **`src/gui/sp_extract_gui.py`**：Tkinter 界面；只负责交互，通过 `subprocess` 调 `spe-cli.dll`。
  设置保存在 `%APPDATA%\SilverPalaceExtractor\settings.json`（`gameRoot` / `outputDir`）。
- **`scripts/build.ps1`**：构建；**`scripts/package.ps1`**：把 Release 输出 + GUI + 启动器复制到 `dist/`。
- **`research/`**：调研源码与验证脚本（不放进 dist）。其中 `research/CUE4Parse/CUE4Parse-cdfa8a2`
  是构建依赖（`CUE4Parse` 与 `CUE4Parse-Conversion` 两个项目引用）。

## 2. 资源发现规则

```
SilverPalace/Content/ArtRes/CharRes/Hero/<角色名>/…/SK_*.uasset
```

- 只接受 `SK_` 开头、`.uasset` 结尾的包；
- 排除文件名包含 `_Physics` 或 `_Skeleton` 的辅助包（PhysicsAsset / Physics_Rendering / Shadow / Skeleton 等）；
- 路径包含 `/Weapon/` 归为 `weapon`，其余归为 `role`；
- 排除 `AssetRes` 共享目录；要求至少有一个 role 部件才算一个角色。
- 本机扫描到的角色：**Alf, Argos, Ashley, Bentham, Cynthia, Firtho, Gratia, Grimm, Guna, Hugin, Lisa, Lorin, Munin, Rex, Rosy, Skink**（16 个）。

### 导出流程

1. `GameCatalog.Open(gameRoot, keysPath)`：
   - `new DefaultFileProvider(gameRoot, SearchOption.AllDirectories, false,
     new VersionContainer(EGame.GAME_SilverPalace, ETexturePlatform.DesktopMobile))`
   - `SubmitKey(new FGuid(), mainKey)` + 每个 `dynamicKeys[{guid,key}]` 的 `SubmitKey`
   - `PostMount()`
2. 对每个 `PartInfo.PackagePath`：`TryLoadPackage` → `GetExports()` → 找 `USkeletalMesh`
3. `ExportSession.Add(mesh)` 全部加进一个会话；`RunAsync(rawDir, options)`：
   ```csharp
   new ExportOptions(
       meshFormat: EMeshFormat.Gltf2,
       texturePlatform: ETexturePlatform.DesktopMobile,
       textureFormat: ETextureFormat.Png,
       materialDepth: EMaterialDepth.TopLayerOnly,
       exportMaterials: true,
       exportMorphTargets: true,
       socketFormat: ESocketFormat.Bone)
   ```
4. `ExportResult.ObjectPath` = `<包路径（去 .uasset）>.<Mesh Name>`，据此把 `.glb` 对应回部件；
   `.png` 放入 `textures/`，`.json` 放入 `materials/`；最后写 `manifest.json`、`README.txt`。
   原始 `raw/` 如果只剩空目录会删掉。

> 注意：`ExportResult` 的文件名可能来自导出器内部命名，因此映射是按 `ObjectPath`，不是按文件名猜测。

## 3. 构建（本机环境）

环境：Windows、`.NET SDK 10.0.100`（`C:\Program Files\dotnet`）、`py -3.13`（含 Tk 8.6）、
Blender 4.4.3（仅验证用，位于 `E:\programs\vibe coding\tools\blender\blender-4.4.3-windows-x64`）。

本机 SDK 有两点特殊情况，`scripts/build.ps1` 已处理：

1. **Roslyn `bincore` 缺两个 DLL**：`C:\Program Files\dotnet\sdk\10.0.100\Roslyn\bincore` 中缺
   `Microsoft.CodeAnalysis.dll` 与 `Microsoft.CodeAnalysis.CSharp.dll`（SDK 根目录有）。直接运行
   `csc.exe` 会静默 exit 1 / “Could not load file or assembly Microsoft.CodeAnalysis”。
   我们在 `research/dotnet-roslyn/` 复制了一份 bincore 并补上这两个 DLL，构建时传
   `-p:CscToolPath=…\research\dotnet-roslyn`。
2. **csc 命令行超过 Windows 32K 限制**：CUE4Parse 有 ~2,084 个 `.cs`，生成的命令行 ~127K 字符，
   在本机又连不上 Roslyn 编译器服务器（VBCSCompiler 也因缺 DLL 直接退出）。
   `research/CUE4Parse/.../CUE4Parse/Directory.Build.targets` 把 `@(Compile)` 复制到 `_SpeSources`、
   清空 `Compile`，在 `CoreCompile` 前写 `obj/.../spe-sources.rsp` 并设置
   `CompilerResponseFile`，把源文件列表移入响应文件（命令行降到 25K）。
3. 本机还缺 `Microsoft.NETCore.App.Host.win-x64 10.0.0` apphost 包 → 项目设置
   `<UseAppHost>false</UseAppHost>`，因此通过 `dotnet spe-cli.dll` 运行（`run_cli.cmd` 已封装）。

```powershell
cd "E:\programs\vibe coding\SilverPalaceExtractor"
powershell -ExecutionPolicy Bypass -File .\scripts\build.ps1 -NoRestore
powershell -ExecutionPolicy Bypass -File .\scripts\package.ps1
```

首次构建需要 `dotnet restore`（CUE4Parse 的 NuGet 包已在 `~/.nuget/packages` 缓存中）；之后 `-NoRestore` 使用缓存。
在正常完整安装的 .NET 10 SDK 上，可以忽略 1–3：直接 `dotnet build src\SilverPalaceExtractor\SilverPalaceExtractor.csproj -c Release -p:CUE4PARSE_SKIP_NATIVE=true`。

> `CUE4PARSE_SKIP_NATIVE=true` 跳过 CUE4Parse-Natives 的 CMake 原生构建（本机没有 cmake）；不影响本工具所用的 mesh/texture 解码路径。

## 4. 密钥 / 游戏版本升级

- `config/keys.json` 结构（FModel 动态 Key 端点导出）：

  ```json
  { "mainKey": "0x…（64 hex）",
    "dynamicKeys": [ { "guid": "B7D04593…（32 hex，FGuid 文本格式）", "key": "0xAFFD…（64 hex）" }, … ] }
  ```

  `mainKey` 对应全零 GUID（静态 key）；每条 `dynamicKeys` 通过 `SubmitKey(new FGuid(guid), new FAesKey(key))` 提交。
- 来源：<https://github.com/formagGinoo/silverpalace-keys>（`global/keys.json` 或 `cn/keys.json` 内容一致；对应说明为游戏 1.0.1.3）。
  本机 `Saved\Version\Version.txt` = 1.0.0.31，启动器 1.2.8.2416；用这份 key 成功挂载并导出。
- 若游戏更新后挂载失败/很多资源读不出来：等 keys 仓库更新（同一路径），下载新版 `keys.json` 覆盖
  `config/keys.json` 和 `dist/keys.json` 即可，无需改代码。若只是个别新角色/新包缺 key，则可能是 dynamicKeys 没覆盖到。
- CUE4Parse 的 Silver Palace 支持在 2026-12-14 的 `cdfa8a2` 才加入（FModel dev 提交 `394a2445` 只是 bump 了该子模块）。
  更新 CUE4Parse：用新的 `CUE4Parse` / `CUE4Parse-Conversion` 替换 `research/CUE4Parse/...`，保持 csproj 的 ProjectReference 指向即可。
  `research/` 里还保留了调研用的 repak-sp、sp-dumper、umodel 专用版等（未被产品使用）。

## 5. 扩展点 / TODO

- **动画**：`UAnimSequence` 可经 `ExportSession.Add(anim)` 导出（`EMeshFormat` 同级的 Anim 格式，或 UEFormat）。
  目前选项未启用 `ExportAnimations` 概念（`ExportSession` 会自动处理 `UAnimationAsset`）。需要额外的 UI 选项与验证。
- **合并为单个 GLB / 单套骨架**：目前每部件一份 GLB。若要一体骨架：可写 Blender 后处理（保留 Body Armature，
  把其它网格 Armature Modifier 指向它），或在 C# 侧用 SharpGLTF 自己重写 skin 引用。
- **其它分类**：BOSS / NPC / EnvAnimals / Titan / 皮肤变体；`GameCatalog.GetCharacters()` 目前只匹配 `/CharRes/Hero/`。
- **中文名/角色立绘**：可从游戏表数据（sp-dumper 的 grouped/characters 或本地化 textmaps）映射显示名。
- **预览**：项目已有 Blender 无头验证脚本（`research/blender_probe*.py`）可改造成“导出后自动渲染缩略图”。

## 6. 已踩过的坑

- 用 `provider.Files.Values` 需在 `PostMount()` 之后（`Initialize` 之后 `Files` 可能仍为 0；probe 一开始打印 0 即此原因）。
- `DefaultFileProvider.Initialize()` 必须指向**游戏资源根目录**（包含 `Content` 与 `Saved`，即 `…\Silver Palace\SilverPalace`）
  并 `SearchOption.AllDirectories`；只指到 `Content\Paks` 会漏掉 `Saved\PersistentDownloadDir\Paks` 下的绝大多数角色包（CharRes 为 0）。
- `FGuid` 的字符串正好就是 FModel 的文本格式，直接 `new FGuid(text)`。
- `USkeletalMesh` 的 `ExportResult.ObjectPath` 用的是**去掉 `.uasset` 扩展名**的包路径 + `.` + Mesh 名，
  不是 `part.PackagePath + "." + name`（后者带 `.uasset` 会匹配不上，第一版出现过 “0 GLB”）。
- `ExportSession.Add(mesh)` 一次会话可放多个 mesh；结果包含 mesh/材质/贴图等全部条目（本次 7 个部件 → 80 条结果）。
- CUE4Parse 的 SkinnedAssetExporter 用 bone socket 格式 `ESocketFormat.Bone` 时，Blender 导入后会多出用于骨骼显示
  的 `Icosphere*` 小网格（glTF 导入器为骨骼自定义形状生成），属正常现象，不是模型的一部分。
