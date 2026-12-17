using System.Text.Json;
using System.Text.Json.Serialization;
using CUE4Parse.Encryption.Aes;
using CUE4Parse.FileProvider;
using CUE4Parse.UE4.Assets.Exports.Material;
using CUE4Parse.UE4.Assets.Exports.SkeletalMesh;
using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse.UE4.Objects.Core.Misc;
using CUE4Parse.UE4.Versions;
using CUE4Parse_Conversion;
using CUE4Parse_Conversion.Options;

namespace SilverPalaceExtractor;

public sealed class PartInfo
{
    public required string Name { get; init; }
    public required string Kind { get; init; }
    public required string PackagePath { get; init; }
}

public sealed class CharacterInfo
{
    public required string Name { get; init; }
    public required List<PartInfo> Parts { get; init; }
}

public sealed class ExportedPart
{
    public required string Name { get; init; }
    public required string Kind { get; init; }
    public required string Glb { get; init; }
    public required long Bytes { get; init; }
    public required string Source { get; init; }
}

public sealed class ExportSummary
{
    [JsonPropertyName("character")] public required string Character { get; init; }
    [JsonPropertyName("outputDir")] public required string OutputDir { get; init; }
    [JsonPropertyName("parts")] public List<ExportedPart> Parts { get; init; } = [];
    [JsonPropertyName("textures")] public int Textures { get; set; }
    [JsonPropertyName("materials")] public int Materials { get; set; }
    [JsonPropertyName("failures")] public List<string> Failures { get; init; } = [];
}

/// <summary>Opens a Silver Palace installation with the public community AES keys and exposes hero character exports.</summary>
public sealed class GameCatalog : IDisposable
{
    public const string GameKeyVersion = "Silver Palace / GAME_SilverPalace (UE 5.4)";

    private readonly DefaultFileProvider _provider;

    public string GameRoot { get; }
    public int KeyCount { get; }

    private GameCatalog(DefaultFileProvider provider, string gameRoot, int keyCount)
    {
        _provider = provider;
        GameRoot = gameRoot;
        KeyCount = keyCount;
    }

    public static GameCatalog Open(string gameRoot, string keysPath)
    {
        gameRoot = Path.GetFullPath(gameRoot);
        if (!Directory.Exists(gameRoot))
            throw new DirectoryNotFoundException("游戏目录不存在: " + gameRoot);
        if (!File.Exists(keysPath))
            throw new FileNotFoundException("找不到 AES 密钥文件: " + keysPath + "（可用 --keys 指定）", keysPath);

        var versions = new VersionContainer(EGame.GAME_SilverPalace, ETexturePlatform.DesktopMobile);
        var provider = new DefaultFileProvider(gameRoot, SearchOption.AllDirectories, false, versions);
        provider.Initialize();

        using var doc = JsonDocument.Parse(File.ReadAllText(keysPath));
        var root = doc.RootElement;
        var keyCount = 0;
        if (root.TryGetProperty("mainKey", out var mainKey) && mainKey.GetString() is { Length: > 0 } mk)
        {
            provider.SubmitKey(new FGuid(), new FAesKey(mk));
            keyCount++;
        }
        if (root.TryGetProperty("dynamicKeys", out var dynamicKeys) && dynamicKeys.ValueKind == JsonValueKind.Array)
        {
            foreach (var e in dynamicKeys.EnumerateArray())
            {
                var guidText = e.GetProperty("guid").GetString();
                var keyText = e.GetProperty("key").GetString();
                if (string.IsNullOrWhiteSpace(guidText) || string.IsNullOrWhiteSpace(keyText)) continue;
                provider.SubmitKey(new FGuid(guidText), new FAesKey(keyText));
                keyCount++;
            }
        }
        provider.PostMount();
        return new GameCatalog(provider, gameRoot, keyCount);
    }

    public int MountedFileCount => _provider.Files.Count;

    /// <summary>Finds one mounted package by exact path, suffix or substring (diagnostics helper).</summary>
    public string? FindPackagePath(string query)
    {
        foreach (var f in _provider.Files.Values)
        {
            if (f.Path.Equals(query, StringComparison.OrdinalIgnoreCase)) return f.Path;
        }
        foreach (var f in _provider.Files.Values)
        {
            if (f.Path.EndsWith(query, StringComparison.OrdinalIgnoreCase)) return f.Path;
        }
        foreach (var f in _provider.Files.Values)
        {
            if (f.Path.Contains(query, StringComparison.OrdinalIgnoreCase)) return f.Path;
        }
        return null;
    }

    /// <summary>Returns every mounted package path containing the query (deduplicated, sorted).</summary>
    public List<string> FindPaths(string query)
    {
        return _provider.Files.Values
            .Select(f => f.Path)
            .Where(p => p.Contains(query, StringComparison.OrdinalIgnoreCase))
            .Distinct(StringComparer.OrdinalIgnoreCase)
            .OrderBy(p => p, StringComparer.OrdinalIgnoreCase)
            .ToList();
    }

    /// <summary>Returns the export class names of a package, for diagnostics.</summary>
    public List<string> DescribePackage(string packagePath)
    {
        var rows = new List<string>();
        if (!_provider.TryLoadPackage(packagePath, out var package))
        {
            rows.Add("<load failed>");
            return rows;
        }
        foreach (var e in package.GetExports())
            rows.Add($"{e.GetType().Name} | ExportType={e.ExportType} | Name={e.Name}");
        return rows;
    }

    public List<CharacterInfo> GetCharacters()
    {
        var groups = new Dictionary<string, List<PartInfo>>(StringComparer.OrdinalIgnoreCase);

        // The mounted file list can contain the same path more than once (overlapping
        // base/patched containers); keep only the first occurrence.
        var seenPaths = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var file in _provider.Files.Values)
        {
            var path = file.Path;
            if (!seenPaths.Add(path)) continue;
            if (!path.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase)) continue;
            var name = Path.GetFileNameWithoutExtension(path);
            if (!IsExportableMeshName(name)) continue;

            var hero = TryGetHeroName(path);
            if (hero is null) continue;

            var kind = path.Contains("/Weapon/", StringComparison.OrdinalIgnoreCase) ? "weapon" : "role";
            if (!groups.TryGetValue(hero, out var parts)) groups[hero] = parts = [];
            parts.Add(new PartInfo { Name = name, Kind = kind, PackagePath = path });
        }

        var chars = new List<CharacterInfo>();
        foreach (var (hero, parts) in groups.OrderBy(kv => kv.Key, StringComparer.OrdinalIgnoreCase))
        {
            // Skip folders that are not real playable heroes (for example shared AssetRes helpers).
            if (!parts.Any(p => p.Kind == "role")) continue;

            // A few SK_* packages are animation blueprints or other helpers, not skeletal meshes.
            // Verify by loading the package header and checking the actual export class.
            var meshes = new List<PartInfo>();
            foreach (var part in parts)
            {
                try
                {
                    if (!_provider.TryLoadPackage(part.PackagePath, out var package)) continue;
                    if (package.GetExports().Any(e => e is USkeletalMesh)) meshes.Add(part);
                }
                catch
                {
                    // Ignore packages that fail to load at listing time; export will report them.
                }
            }
            if (meshes.Count == 0) continue;

            chars.Add(new CharacterInfo
            {
                Name = hero,
                Parts = meshes
                    .OrderBy(p => p.Kind == "role" ? 0 : 1)
                    .ThenBy(p => p.Name, StringComparer.OrdinalIgnoreCase)
                    .ToList(),
            });
        }
        return chars;
    }

    private static bool IsExportableMeshName(string name)
    {
        if (!name.StartsWith("SK_", StringComparison.OrdinalIgnoreCase)) return false;
        if (name.Contains("_Physics", StringComparison.OrdinalIgnoreCase)) return false;
        if (name.EndsWith("_Skeleton", StringComparison.OrdinalIgnoreCase)) return false;
        return true;
    }

    private static string? TryGetHeroName(string path)
    {
        const string marker = "/CharRes/Hero/";
        var i = path.IndexOf(marker, StringComparison.OrdinalIgnoreCase);
        if (i < 0) return null;
        var rest = path[(i + marker.Length)..];
        var slash = rest.IndexOf('/');
        if (slash <= 0) return null;
        var name = rest[..slash];
        if (name.Equals("AssetRes", StringComparison.OrdinalIgnoreCase)) return null;
        return name;
    }

    public async Task<ExportSummary> ExportCharacterAsync(
        CharacterInfo character,
        IReadOnlyList<PartInfo> parts,
        string outDir,
        Action<string>? log = null,
        CancellationToken ct = default)
    {
        outDir = Path.GetFullPath(outDir);
        var charDir = Path.Combine(outDir, character.Name);
        if (Directory.Exists(charDir)) Directory.Delete(charDir, true);
        var rawDir = Path.Combine(charDir, "raw");
        Directory.CreateDirectory(rawDir);

        var summary = new ExportSummary { Character = character.Name, OutputDir = charDir };

        var session = new ExportSession();
        var loadedParts = new List<(PartInfo Part, string ObjectPath)>();
        foreach (var part in parts)
        {
            ct.ThrowIfCancellationRequested();
            try
            {
                if (!_provider.TryLoadPackage(part.PackagePath, out var package))
                    throw new InvalidOperationException("无法加载资源包（可能是游戏版本变了、缺少对应密钥）");

                USkeletalMesh? mesh = null;
                foreach (var export in package.GetExports())
                {
                    if (export is USkeletalMesh skeletal) { mesh = skeletal; break; }
                }
                if (mesh is null)
                    throw new InvalidOperationException("资源包里没有 USkeletalMesh");

                session.Add(mesh);
                var packageName = part.PackagePath.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase)
                    ? part.PackagePath[..^".uasset".Length]
                    : part.PackagePath;
                loadedParts.Add((part, packageName + "." + mesh.Name));
                log?.Invoke($"[加载] {part.Name} ({part.Kind})");
            }
            catch (Exception ex)
            {
                summary.Failures.Add($"{part.Name}: {ex.Message}");
                log?.Invoke($"[失败] {part.Name}: {ex.Message}");
            }
        }

        if (loadedParts.Count == 0)
        {
            try { Directory.Delete(charDir, true); } catch { /* best effort */ }
            return summary;
        }

        var options = new ExportOptions(
            meshFormat: EMeshFormat.Gltf2,
            texturePlatform: ETexturePlatform.DesktopMobile,
            textureFormat: ETextureFormat.Png,
            materialDepth: EMaterialDepth.TopLayerOnly,
            exportMaterials: true,
            exportMorphTargets: true,
            socketFormat: ESocketFormat.Bone);

        log?.Invoke($"[导出] 正在生成 glTF / 材质 / 贴图（{loadedParts.Count} 个部件）…");
        var results = await session.RunAsync(rawDir, options, ct: ct);
        log?.Invoke($"[导出] 会话完成，共 {results.Count} 个文件的结果。");

        var meshesDir = Path.Combine(charDir, "meshes");
        var texturesDir = Path.Combine(charDir, "textures");
        var materialsDir = Path.Combine(charDir, "materials");
        Directory.CreateDirectory(meshesDir);
        Directory.CreateDirectory(texturesDir);
        Directory.CreateDirectory(materialsDir);

        var objectToPart = loadedParts.ToDictionary(x => x.ObjectPath, x => x.Part, StringComparer.OrdinalIgnoreCase);
        var glbByPart = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        var moved = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

        foreach (var result in results)
        {
            if (!result.Success || result.DiskFilePaths is null)
            {
                summary.Failures.Add($"{result.ObjectPath}: {result.Error?.Message ?? "export failed"}");
                continue;
            }

            foreach (var file in result.DiskFilePaths)
            {
                if (!File.Exists(file)) continue;
                var ext = Path.GetExtension(file).ToLowerInvariant();
                string? dest = null;
                if (ext == ".glb")
                {
                    if (objectToPart.TryGetValue(result.ObjectPath, out var owner))
                    {
                        dest = Path.Combine(meshesDir, Path.GetFileName(file));
                        glbByPart[owner.Name] = Path.GetFileName(dest);
                        summary.Parts.Add(new ExportedPart
                        {
                            Name = owner.Name,
                            Kind = owner.Kind,
                            Glb = "meshes/" + Path.GetFileName(dest),
                            Bytes = 0,
                            Source = owner.PackagePath,
                        });
                    }
                    else
                    {
                        dest = Path.Combine(meshesDir, Path.GetFileName(file));
                    }
                }
                else if (ext == ".png")
                {
                    dest = UniquePath(texturesDir, Path.GetFileName(file));
                    summary.Textures++;
                }
                else if (ext == ".json")
                {
                    dest = UniquePath(materialsDir, Path.GetFileName(file));
                    summary.Materials++;
                }

                if (dest is null) continue;
                File.Move(file, dest, overwrite: true);
                moved.Add(file);
            }
        }

        // Fill real sizes of the delivered GLBs.
        for (var i = 0; i < summary.Parts.Count; i++)
        {
            var p = summary.Parts[i];
            var full = Path.Combine(charDir, p.Glb.Replace('/', Path.DirectorySeparatorChar));
            if (File.Exists(full))
                summary.Parts[i] = new ExportedPart { Name = p.Name, Kind = p.Kind, Glb = p.Glb, Bytes = new FileInfo(full).Length, Source = p.Source };
        }

        // Remove the raw intermediate tree when only empty directories remain.
        try
        {
            if (Directory.Exists(rawDir) && !Directory.EnumerateFiles(rawDir, "*", SearchOption.AllDirectories).Any())
                Directory.Delete(rawDir, true);
        }
        catch { /* best effort */ }

        var manifestPath = Path.Combine(charDir, "manifest.json");
        var jsonOptions = new JsonSerializerOptions
        {
            WriteIndented = true,
            Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
        };
        File.WriteAllText(manifestPath, JsonSerializer.Serialize(summary, jsonOptions));

        var readme = string.Join(Environment.NewLine,
            $"白银之城人物模型提取结果 — {character.Name}",
            "=".PadRight(30, '='),
            "由 SilverPalaceExtractor 生成，仅供个人学习、研究与二创使用。",
            "",
            "meshes/*.glb      可直接导入 Blender 4.x、Unreal Engine 或其它 glTF 2.0 工具的骨骼模型（贴图与基础 PBR 材质已内嵌）。",
            "textures/*.png    glTF 内嵌贴图的副本，可用于自行调整材质。",
            "materials/*.json  原始材质的参数与贴图引用信息。",
            "manifest.json     本次导出的清单（来源资源包、大小、失败项）。",
            "",
            "多个部位（身体、面部、头发、帽子、武器）是分别保存的独立 GLB；它们带有同一套骨架。",
            "在 Blender 中同时导入同一角色的多个 GLB 可组合成完整人物。",
            "");
        File.WriteAllText(Path.Combine(charDir, "README.txt"), readme);

        log?.Invoke($"[完成] {character.Name}: {summary.Parts.Count} 个 GLB，{summary.Textures} 张 PNG，{summary.Materials} 个材质 JSON，失败 {summary.Failures.Count} 项。");
        return summary;
    }

    private static string UniquePath(string dir, string fileName)
    {
        var candidate = Path.Combine(dir, fileName);
        if (!File.Exists(candidate) && !Path.Exists(candidate)) return candidate;
        var stem = Path.GetFileNameWithoutExtension(fileName);
        var ext = Path.GetExtension(fileName);
        for (var i = 2; ; i++)
        {
            candidate = Path.Combine(dir, $"{stem}_{i}{ext}");
            if (!Path.Exists(candidate)) return candidate;
        }
    }

    public void Dispose() => _provider.Dispose();
}
