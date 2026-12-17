using System.Text;
using System.Text.Json;

namespace SilverPalaceExtractor;

internal static class Cli
{
    public static async Task<int> RunAsync(string[] args)
    {
        Console.OutputEncoding = Encoding.UTF8;
        if (args.Length == 0 || args[0] is "-h" or "--help" or "help")
        {
            PrintHelp();
            return 0;
        }

        var cmd = args[0].ToLowerInvariant();
        Opts o;
        try { o = new Opts(args.Skip(1).ToArray()); }
        catch (Exception ex) { Console.Error.WriteLine("参数错误: " + ex.Message); return 2; }

        try
        {
            return cmd switch
            {
                "list" => DoList(o),
                "parts" => DoParts(o),
                "export" => await DoExportAsync(o),
                "export-all" => await DoExportAllAsync(o),
                "doctor" => DoDoctor(o),
                "peek" => DoPeek(o),
                "find" => DoFind(o),
                _ => Unknown(cmd),
            };
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("错误: " + ex.Message);
            return 1;
        }
    }

    private static void PrintHelp()
    {
        Console.WriteLine("""
白银之城人物模型提取器 — CLI
================================
用法:
  spe-cli list [--search 词] [--json]
      列出可提取的角色。--json 输出可供图形界面读取的 JSON。
  spe-cli parts <角色名> [--json]
      显示一个角色的全部可导出部件（身体/面部/头发/服装/武器）。
  spe-cli export <角色名> --out <输出目录> [--kind all|role|weapon]
      导出一个角色的全部或部分部件（默认 all）。
  spe-cli export-all --out <输出目录> [--kind all|role|weapon] [--search 词]
      批量导出所有匹配的角色。
  spe-cli doctor
      检查游戏目录、密钥、可挂载资源和角色数量。
  spe-cli find <路径片段> [...更多]
      列出挂载资源中路径包含该片段的包（诊断用）。

通用选项:
  --game <路径>    《白银之城》的 SilverPalace 资源根目录（包含 Content 与 Saved）。
                   也可以指向上一级 "Silver Palace" 目录，程序会自动规范化。
  --keys <路径>    AES 密钥 JSON（默认：程序同目录的 keys.json）。

输出:
  <输出目录>/<角色名>/meshes/*.glb      带骨骼、权重、基础 PBR 材质与内嵌贴图的 glTF
  <输出目录>/<角色名>/textures/*.png    贴图副本
  <输出目录>/<角色名>/materials/*.json  原始材质参数与贴图引用
  <输出目录>/<角色名>/manifest.json     导出清单

免责声明:
  非官方研究/二创工具。游戏资源版权归其权利人所有；请仅在遵守游戏条款与法律的前提下使用。
""");
    }

    private static int Unknown(string cmd)
    {
        Console.Error.WriteLine($"未知命令: {cmd}");
        PrintHelp();
        return 2;
    }

    private static string ResolveGame(Opts o) => GameLocator.Resolve(o.Get("game"));

    private static string ResolveKeys(Opts o)
    {
        var k = o.Get("keys");
        if (!string.IsNullOrEmpty(k)) return Path.GetFullPath(k);
        var beside = Path.Combine(AppContext.BaseDirectory, "keys.json");
        if (File.Exists(beside)) return beside;
        throw new FileNotFoundException("找不到 keys.json。请把它放到程序同目录，或用 --keys 指定。");
    }

    private static int DoList(Opts o)
    {
        using var cat = GameCatalog.Open(ResolveGame(o), ResolveKeys(o));
        var chars = cat.GetCharacters();
        var search = o.Get("search");
        if (!string.IsNullOrEmpty(search))
            chars = chars.Where(c => c.Name.Contains(search, StringComparison.OrdinalIgnoreCase)).ToList();

        if (o.Has("json"))
        {
            var payload = new
            {
                game = cat.GameRoot,
                files = cat.MountedFileCount,
                characters = chars.Select(c => new
                {
                    name = c.Name,
                    roleParts = c.Parts.Where(p => p.Kind == "role").Select(p => new { p.Name, p.Kind, p.PackagePath }),
                    weaponParts = c.Parts.Where(p => p.Kind == "weapon").Select(p => new { p.Name, p.Kind, p.PackagePath }),
                }),
            };
            Console.WriteLine(JsonSerializer.Serialize(payload, JsonOpts));
            return 0;
        }

        Console.WriteLine($"游戏目录: {cat.GameRoot}");
        Console.WriteLine($"可用角色 {chars.Count} 个（游戏资源 {cat.MountedFileCount} 个文件）:");
        foreach (var c in chars)
        {
            var role = c.Parts.Count(p => p.Kind == "role");
            var weapon = c.Parts.Count(p => p.Kind == "weapon");
            Console.WriteLine($"  {c.Name,-12} 角色部件 {role} 个，武器部件 {weapon} 个");
        }
        Console.WriteLine("用 `spe-cli parts <角色名>` 查看部件；用 `spe-cli export <角色名> --out <目录>` 导出。");
        return 0;
    }

    private static int DoParts(Opts o)
    {
        if (o.Positionals.Count == 0)
        {
            Console.Error.WriteLine("用法: spe-cli parts <角色名>");
            return 2;
        }
        var name = o.Positionals[0];
        using var cat = GameCatalog.Open(ResolveGame(o), ResolveKeys(o));
        var c = cat.GetCharacters().FirstOrDefault(x => x.Name.Equals(name, StringComparison.OrdinalIgnoreCase));
        if (c is null)
        {
            Console.Error.WriteLine($"找不到角色：{name}");
            return 1;
        }
        if (o.Has("json"))
        {
            Console.WriteLine(JsonSerializer.Serialize(new
            {
                name = c.Name,
                parts = c.Parts.Select(p => new { p.Name, p.Kind, p.PackagePath }),
            }, JsonOpts));
            return 0;
        }
        Console.WriteLine($"{c.Name} 的可导出部件（{c.Parts.Count} 个）:");
        foreach (var p in c.Parts)
            Console.WriteLine($"  [{p.Kind,-6}] {p.Name}\n           {p.PackagePath}");
        return 0;
    }

    private static List<PartInfo> SelectParts(CharacterInfo c, string kind)
    {
        kind = (kind ?? "all").ToLowerInvariant();
        return kind switch
        {
            "all" => c.Parts,
            "role" => c.Parts.Where(p => p.Kind == "role").ToList(),
            "weapon" => c.Parts.Where(p => p.Kind == "weapon").ToList(),
            _ => throw new ArgumentException($"--kind 只能是 all、role 或 weapon（收到 {kind}）"),
        };
    }

    private static async Task<int> DoExportAsync(Opts o)
    {
        if (o.Positionals.Count == 0)
        {
            Console.Error.WriteLine("用法: spe-cli export <角色名> --out <输出目录>");
            return 2;
        }
        var name = o.Positionals[0];
        var outDir = o.Get("out") ?? Path.Combine(Directory.GetCurrentDirectory(), "output");
        var kind = o.Get("kind") ?? "all";
        using var cat = GameCatalog.Open(ResolveGame(o), ResolveKeys(o));
        var c = cat.GetCharacters().FirstOrDefault(x => x.Name.Equals(name, StringComparison.OrdinalIgnoreCase));
        if (c is null)
        {
            Console.Error.WriteLine($"找不到角色：{name}。可用 list 查看角色名。");
            return 1;
        }

        var parts = SelectParts(c, kind);
        var summary = await cat.ExportCharacterAsync(c, parts, outDir, Console.WriteLine);
        Console.WriteLine($"输出目录: {summary.OutputDir}");
        if (summary.Failures.Count > 0)
        {
            Console.Error.WriteLine("有失败项:");
            foreach (var f in summary.Failures) Console.Error.WriteLine("  - " + f);
        }
        if (o.Has("json")) Console.WriteLine(JsonSerializer.Serialize(summary, JsonOpts));
        return summary.Parts.Count > 0 ? 0 : 1;
    }

    private static async Task<int> DoExportAllAsync(Opts o)
    {
        var outDir = o.Get("out") ?? Path.Combine(Directory.GetCurrentDirectory(), "output");
        var kind = o.Get("kind") ?? "all";
        var search = o.Get("search");
        using var cat = GameCatalog.Open(ResolveGame(o), ResolveKeys(o));
        var chars = cat.GetCharacters();
        if (!string.IsNullOrEmpty(search))
            chars = chars.Where(c => c.Name.Contains(search, StringComparison.OrdinalIgnoreCase)).ToList();

        var summaries = new List<ExportSummary>();
        var ok = 0;
        foreach (var c in chars)
        {
            Console.WriteLine($"\n===== {c.Name} ({summaries.Count + 1}/{chars.Count}) =====");
            try
            {
                var s = await cat.ExportCharacterAsync(c, SelectParts(c, kind), outDir, Console.WriteLine);
                summaries.Add(s);
                if (s.Parts.Count > 0) ok++;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"[失败] {c.Name}: {ex.Message}");
            }
        }
        Console.WriteLine($"\n批量导出完成：{ok}/{chars.Count} 个角色成功 → {Path.GetFullPath(outDir)}");
        if (o.Has("json")) Console.WriteLine(JsonSerializer.Serialize(summaries, JsonOpts));
        return ok > 0 ? 0 : 1;
    }

    private static int DoPeek(Opts o)
    {
        if (o.Positionals.Count == 0)
        {
            Console.Error.WriteLine("用法: spe-cli peek <包路径或路径片段> [...更多]");
            return 2;
        }
        using var cat = GameCatalog.Open(ResolveGame(o), ResolveKeys(o));
        foreach (var arg in o.Positionals)
        {
            var path = cat.FindPackagePath(arg);
            Console.WriteLine($"== {arg}{(path is null ? " (未找到匹配包)" : " => " + path)}");
            if (path is null) continue;
            foreach (var row in cat.DescribePackage(path)) Console.WriteLine("  " + row);
        }
        return 0;
    }

    private static int DoFind(Opts o)
    {
        if (o.Positionals.Count == 0)
        {
            Console.Error.WriteLine("用法: spe-cli find <路径片段> [...更多]");
            return 2;
        }
        using var cat = GameCatalog.Open(ResolveGame(o), ResolveKeys(o));
        foreach (var arg in o.Positionals)
        {
            var list = cat.FindPaths(arg);
            Console.WriteLine($"== {arg} ({list.Count})");
            foreach (var path in list) Console.WriteLine("  " + path);
        }
        return 0;
    }

    private static int DoDoctor(Opts o)
    {
        var gameRoot = ResolveGame(o);
        var keys = ResolveKeys(o);
        Console.WriteLine($"游戏目录: {gameRoot}");
        Console.WriteLine($"AES 密钥: {keys}");
        var start = DateTime.UtcNow;
        using var cat = GameCatalog.Open(gameRoot, keys);
        var chars = cat.GetCharacters();
        Console.WriteLine($"已提交密钥: {cat.KeyCount} 个");
        Console.WriteLine($"扫描耗时: {(DateTime.UtcNow - start).TotalSeconds:F2}s");
        Console.WriteLine($"已挂载资源文件: {cat.MountedFileCount} 个");
        Console.WriteLine($"可导出角色: {chars.Count} 个（{string.Join(", ", chars.Select(c => c.Name))}）");
        var sample = chars.SelectMany(c => c.Parts).FirstOrDefault(p => p.Kind == "role");
        if (sample is not null)
        {
            Console.WriteLine($"首个角色包: {sample.PackagePath}");
            Console.WriteLine("提示: 运行 `spe-cli export <角色名> --out <输出目录>` 做完整导出验证。");
        }
        return chars.Count > 0 ? 0 : 1;
    }

    private static readonly JsonSerializerOptions JsonOpts = new()
    {
        WriteIndented = false,
        Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
    };
}

internal sealed class Opts
{
    private readonly Dictionary<string, string> _values = new(StringComparer.OrdinalIgnoreCase);
    public List<string> Positionals { get; } = [];

    public Opts(string[] args)
    {
        for (var i = 0; i < args.Length; i++)
        {
            var a = args[i];
            if (!a.StartsWith("--")) { Positionals.Add(a); continue; }
            var key = a[2..];
            string? value = null;
            var eq = key.IndexOf('=');
            if (eq >= 0) { value = key[(eq + 1)..]; key = key[..eq]; }
            else if (i + 1 < args.Length && !args[i + 1].StartsWith("--")) value = args[++i];
            _values[key] = value ?? "true";
        }
    }

    public string? Get(string key) => _values.TryGetValue(key, out var v) ? v : null;
    public bool Has(string key) => _values.ContainsKey(key);
}

/// <summary>Finds the Silver Palace installation on this Windows machine.</summary>
internal static class GameLocator
{
    public static string Resolve(string? requested)
    {
        if (!string.IsNullOrWhiteSpace(requested))
        {
            var r = Normalize(requested);
            if (r is not null) return r;
            throw new DirectoryNotFoundException("--game 指定的目录不是有效的《白银之城》资源目录: " + requested);
        }

        var env = Environment.GetEnvironmentVariable("SILVER_PALACE_GAME");
        if (!string.IsNullOrWhiteSpace(env) && Normalize(env) is { } e) return e;

        var saved = ReadSavedPath();
        if (saved is not null && Normalize(saved) is { } s) return s;

        foreach (var candidate in EnumerateCandidates())
        {
            if (Normalize(candidate) is { } n) return n;
        }

        throw new DirectoryNotFoundException(
            "没有找到《白银之城》游戏目录。请用 --game 指向 <安装目录>\\Silver Palace\\SilverPalace（包含 Content 与 Saved 的目录）。");
    }

    private static string? ReadSavedPath()
    {
        try
        {
            var appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
            var settings = Path.Combine(appData, "SilverPalaceExtractor", "settings.json");
            if (File.Exists(settings))
            {
                using var doc = JsonDocument.Parse(File.ReadAllText(settings));
                if (doc.RootElement.TryGetProperty("gameRoot", out var gr)) return gr.GetString();
            }
        }
        catch { /* ignore malformed settings */ }
        return null;
    }

    private static IEnumerable<string> EnumerateCandidates()
    {
        var roots = new List<string>();
        foreach (var drive in DriveInfo.GetDrives())
        {
            try
            {
                if (drive.DriveType is not (DriveType.Fixed or DriveType.Removable)) continue;
                var d = drive.RootDirectory.FullName;
                roots.Add(Path.Combine(d, "downloads", "SilverPalaceLauncherCN", "Silver Palace", "SilverPalace"));
                roots.Add(Path.Combine(d, "downloads", "SilverPalaceLauncherCN", "Silver Palace"));
                roots.Add(Path.Combine(d, "SilverPalaceLauncherCN", "Silver Palace", "SilverPalace"));
                roots.Add(Path.Combine(d, "SilverPalaceLauncherCN", "Silver Palace"));
                roots.Add(Path.Combine(d, "Program Files", "Silver Palace", "SilverPalace"));
            }
            catch { /* ignore inaccessible drives */ }
        }
        return roots;
    }

    /// <summary>Accepts the SilverPalace resource root, its parent "Silver Palace" dir, or the Paks dir.</summary>
    public static string? Normalize(string path)
    {
        try
        {
            var full = Path.GetFullPath(path.Trim().Trim('"')).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
            if (LooksLikeRoot(full)) return full;

            var child = Path.Combine(full, "SilverPalace");
            if (LooksLikeRoot(child)) return child;
            child = Path.Combine(full, "Silver Palace", "SilverPalace");
            if (LooksLikeRoot(child)) return child;

            if (full.EndsWith("Paks", StringComparison.OrdinalIgnoreCase))
            {
                var content = Path.GetDirectoryName(full);
                var root = content is null ? null : Path.GetDirectoryName(content);
                if (root is not null && LooksLikeRoot(root)) return root;
            }
            var parent = Path.GetDirectoryName(full);
            if (parent is not null && LooksLikeRoot(parent)) return parent;
            return null;
        }
        catch { return null; }
    }

    private static bool LooksLikeRoot(string dir) =>
        Directory.Exists(Path.Combine(dir, "Content", "Paks")) && Directory.Exists(Path.Combine(dir, "Saved"));
}
