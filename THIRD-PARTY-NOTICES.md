# Third-party notices / 第三方组件说明

本项目的原创代码（`src/`、`scripts/`、文档）采用 MIT License（见 `LICENSE`）。
下列第三方组件/资料各自遵循其许可证；它们不被本项目的 MIT 许可覆盖。

## 随源码用于构建的组件（Apache-2.0）

- **CUE4Parse** — Unreal Engine archives & packages parser by FabianFG
  - <https://github.com/FabianFG/CUE4Parse>，本仓库固定提交 `cdfa8a2`（2026-12-14，含 Silver Palace 支持）
  - 位置：`research/CUE4Parse/CUE4Parse-cdfa8a2/CUE4Parse` 及 `CUE4Parse-Conversion`
  - 许可证：Apache License 2.0（见该目录的 `LICENSE` 文件）
  - 它的 NuGet 依赖（Blake3、BouncyCastle、SharpGLTF、SixLabors.ImageSharp、SkiaSharp、Serilog、K4os.LZ4、
    OodleSharp、ZstdSharp.Port 等）各自遵循其许可证，详见 `CUE4Parse/obj/project.assets.json` 及 NuGet 包元数据。
- **.NET 10 / NuGet 包**：构建与运行时使用 Microsoft .NET 的 MIT 许可运行时与各 NuGet 包的许可。

## 仅用于调研、不随产品分发的工具（`research/`）

- **FModel** (4sval/FModel) — 仅用于确认 FModel QA 构建 `394a2445` 引入了 CUE4Parse Silver Palace 更新；未复制其代码。
- **sp-dumper** (jokelbaf, GPL-3.0) — 仅查阅其 README 了解 Silver Palace 资源布局与密钥格式；未复制其代码。
- **repak-sp** (jokelbaf, MIT/Apache-2.0) 与 **repak-py** — 仅用于确认 Silver Palace 的 pakchunk 加密派生方式（BLAKE3(master||pak名)）。
- **UE Viewer / umodel 专用版 (Gildor / spiritovod)** — 仅调研参考，未在产品中使用。

## 密钥数据（互操作性用途）

- <https://github.com/formagGinoo/silverpalace-keys> — `global/keys.json`（`mainKey` + 648 个 `dynamicKeys`）
  为本项目 `config/keys.json` 的来源。
- <https://github.com/BaiNingBing673/silver-palace-keys> — 另一份公开的 Silver Palace AES key 列表与 FModel 使用说明（交叉参考）。
  该项目仅以 MIT 许可发布其自身文件；AES 密钥是对公开游戏客户端进行互操作性研究得到的数值，游戏资产本身版权仍归权利人。

## 游戏与商标

《白银之城》/ Silver Palace 及其所有游戏内模型、贴图、名称、商标与代码版权归 Silver Studio / Elementa 及其关联公司所有。
本项目是**非官方**爱好者研究/二创工具，与上述公司没有任何隶属、合作、授权或背书关系；源码与 `dist` 不包含游戏资产，`output/Skink` 仅是本机验证导出示例，请勿分发。
