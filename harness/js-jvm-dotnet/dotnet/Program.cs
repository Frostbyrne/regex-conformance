// .NET System.Text.RegularExpressions harness (PROTOCOL.md). argv[0] = interp | compiled | nonbacktracking.
// Offsets converted from UTF-16 units to code points.
// fullmatch: .NET has no full-match API; the raw pattern is compiled first (errors reported from it), then
//   \A(?:re)\z is matched (with "\n" before ")" when the x flag is set, so a trailing "# comment" cannot eat it).
// findall: Match/NextMatch loop; after an empty match that sits before a surrogate pair we restart at the next
//   code point (PROTOCOL.md) instead of the native one-UTF-16-unit advance.
// groups: reported in .NET group-number order (Groups[1..]); note .NET numbers named groups after unnamed ones.
// Timeouts: matchTimeout = RX_TIMEOUT_MS (default 10000) -> "err:timeout".
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;

static class Rx
{
    static readonly SortedDictionary<string, RegexOptions> Flags = new(StringComparer.Ordinal)
    {
        ["i"] = RegexOptions.IgnoreCase,
        ["m"] = RegexOptions.Multiline,
        ["s"] = RegexOptions.Singleline,
        ["x"] = RegexOptions.IgnorePatternWhitespace,
        ["u"] = RegexOptions.None, // .NET is always UTF-16/Unicode: no-op
        ["culture_invariant"] = RegexOptions.CultureInvariant,
        ["ecma"] = RegexOptions.ECMAScript,
    };
    static RegexOptions Base = RegexOptions.None;
    static TimeSpan Timeout = TimeSpan.FromMilliseconds(10000);

    static string UnicodeVersion()
    {
        (int cp, string v)[] probes = { (0x2FFC, "15.1"), (0x1C89, "16.0"), (0x088F, "17.0"), (0x0558, "18.0") };
        string ver = "15.0";
        foreach (var (cp, v) in probes)
            if (CharUnicodeInfo.GetUnicodeCategory(cp) != UnicodeCategory.OtherNotAssigned) ver = v;
        return ver + ".0";
    }

    static string Trunc(string s) => s == null ? "null" : (s.Length > 200 ? s.Substring(0, 200) : s);

    static int[] CpMap(string s)
    {
        var map = new int[s.Length + 1];
        int cp = 0;
        for (int i = 0; i < s.Length; i++)
        {
            map[i] = cp;
            if (char.IsHighSurrogate(s[i]) && i + 1 < s.Length && char.IsLowSurrogate(s[i + 1])) map[++i] = cp;
            cp++;
        }
        map[s.Length] = cp;
        return map;
    }

    sealed class Raw { public string Json; }

    static object Run(Dictionary<string, object> c)
    {
        var opts = Base;
        bool x = false;
        if (c.TryGetValue("flags", out var fo) && fo is List<object> fl)
            foreach (var f in fl)
            {
                if (!(f is string fs) || !Flags.TryGetValue(fs, out var o)) return "err:unsupported flag " + f;
                opts |= o;
                if (fs == "x") x = true;
            }
        string re = (string)c["re"], s = (string)c["s"];
        string mode = c.TryGetValue("mode", out var mo) && mo is string ms ? ms : "search";
        Regex rx;
        try
        {
            rx = new Regex(re, opts, Timeout);
            if (mode == "fullmatch") rx = new Regex("\\A(?:" + re + (x ? "\n" : "") + ")\\z", opts, Timeout);
        }
        catch (Exception e)
        {
            return "err:compile:" + Trunc(e.GetType().Name + ":" + e.Message);
        }
        try
        {
            var spans = new List<(int, int)>();
            Match first = null;
            if (mode == "findall")
            {
                var m = rx.Match(s);
                while (m.Success)
                {
                    first ??= m;
                    spans.Add((m.Index, m.Index + m.Length));
                    int e = m.Index + m.Length;
                    if (m.Length == 0 && e + 1 < s.Length && char.IsHighSurrogate(s[e]) && char.IsLowSurrogate(s[e + 1]))
                        m = rx.Match(s, e + 2);
                    else m = m.NextMatch();
                }
            }
            else
            {
                var m = rx.Match(s);
                if (m.Success) { first = m; spans.Add((m.Index, m.Index + m.Length)); }
            }
            var cp = CpMap(s);
            var sb = new StringBuilder("{\"m\":[");
            for (int k = 0; k < spans.Count; k++)
            {
                if (k > 0) sb.Append(',');
                sb.Append('[').Append(cp[spans[k].Item1]).Append(',').Append(cp[spans[k].Item2]).Append(']');
            }
            sb.Append("],\"groups\":[");
            if (first != null)
                for (int g = 1; g < first.Groups.Count; g++)
                {
                    if (g > 1) sb.Append(',');
                    var gr = first.Groups[g];
                    if (!gr.Success) sb.Append("null");
                    else sb.Append('[').Append(cp[gr.Index]).Append(',').Append(cp[gr.Index + gr.Length]).Append(']');
                }
            sb.Append("]}");
            return new Raw { Json = sb.ToString() };
        }
        catch (RegexMatchTimeoutException)
        {
            return "err:timeout";
        }
        catch (Exception e)
        {
            return "err:runtime:" + Trunc(e.GetType().Name + ":" + e.Message);
        }
    }

    // ---- minimal JSON (tolerates lone-surrogate \u escapes) ----
    sealed class P
    {
        readonly string t; int i;
        public P(string t) { this.t = t; }
        void Ws() { while (i < t.Length && " \t\r\n".IndexOf(t[i]) >= 0) i++; }
        void Expect(char c) { if (t[i] != c) throw new FormatException($"expected {c} at {i}"); i++; }
        public object Val()
        {
            Ws();
            char c = t[i];
            if (c == '{')
            {
                i++; var m = new Dictionary<string, object>(); Ws();
                if (t[i] == '}') { i++; return m; }
                while (true)
                {
                    Ws(); var k = Str(); Ws(); Expect(':'); m[k] = Val(); Ws();
                    if (t[i] == ',') { i++; continue; }
                    Expect('}'); return m;
                }
            }
            if (c == '[')
            {
                i++; var l = new List<object>(); Ws();
                if (t[i] == ']') { i++; return l; }
                while (true)
                {
                    l.Add(Val()); Ws();
                    if (t[i] == ',') { i++; continue; }
                    Expect(']'); return l;
                }
            }
            if (c == '"') return Str();
            if (string.CompareOrdinal(t, i, "true", 0, 4) == 0) { i += 4; return true; }
            if (string.CompareOrdinal(t, i, "false", 0, 5) == 0) { i += 5; return false; }
            if (string.CompareOrdinal(t, i, "null", 0, 4) == 0) { i += 4; return null; }
            int j = i;
            while (i < t.Length && "+-0123456789.eE".IndexOf(t[i]) >= 0) i++;
            if (i == j) throw new FormatException("bad json at " + i);
            return double.Parse(t.AsSpan(j, i - j), CultureInfo.InvariantCulture);
        }
        string Str()
        {
            Expect('"');
            var sb = new StringBuilder();
            while (true)
            {
                char c = t[i++];
                if (c == '"') return sb.ToString();
                if (c != '\\') { sb.Append(c); continue; }
                char e = t[i++];
                switch (e)
                {
                    case 'n': sb.Append('\n'); break;
                    case 't': sb.Append('\t'); break;
                    case 'r': sb.Append('\r'); break;
                    case 'b': sb.Append('\b'); break;
                    case 'f': sb.Append('\f'); break;
                    case 'u': sb.Append((char)Convert.ToInt32(t.Substring(i, 4), 16)); i += 4; break;
                    default: sb.Append(e); break;
                }
            }
        }
    }

    static void Q(StringBuilder sb, string s)
    {
        sb.Append('"');
        foreach (char c in s)
        {
            if (c == '"' || c == '\\') sb.Append('\\').Append(c);
            else if (c < 0x20 || c > 0x7e) sb.Append("\\u").Append(((int)c).ToString("x4"));
            else sb.Append(c);
        }
        sb.Append('"');
    }

    static int Main(string[] args)
    {
        string which = args.Length > 0 ? args[0] : "interp";
        switch (which)
        {
            case "interp": Base = RegexOptions.None; break;
            case "compiled": Base = RegexOptions.Compiled; break;
            case "nonbacktracking": Base = RegexOptions.NonBacktracking; break;
            default: Console.Error.WriteLine("usage: RxDotnet interp|compiled|nonbacktracking"); return 2;
        }
        var to = Environment.GetEnvironmentVariable("RX_TIMEOUT_MS");
        if (to != null) Timeout = TimeSpan.FromMilliseconds(long.Parse(to));
        // Pin the ambient culture: IgnoreCase without CultureInvariant uses the current culture's casing table.
        CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("en-US");
        CultureInfo.DefaultThreadCurrentCulture = CultureInfo.GetCultureInfo("en-US");
        string impl = $".NET {Environment.Version} System.Text.RegularExpressions " +
                      $"{typeof(Regex).Assembly.GetName().Version} ({which}; culture en-US; Unicode {UnicodeVersion()})";
        var stdin = new StreamReader(Console.OpenStandardInput(), new UTF8Encoding(false));
        var stdout = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)) { AutoFlush = false, NewLine = "\n" };
        string line;
        while ((line = stdin.ReadLine()) != null)
        {
            line = line.Trim();
            if (line.Length == 0) continue;
            var sb = new StringBuilder();
            try
            {
                var req = (Dictionary<string, object>)new P(line).Val();
                req.TryGetValue("op", out var op);
                if ("info".Equals(op))
                {
                    sb.Append("{\"impl\":"); Q(sb, impl); sb.Append(",\"flags\":[");
                    bool f1 = true;
                    foreach (var k in Flags.Keys) { if (!f1) sb.Append(','); f1 = false; Q(sb, k); }
                    sb.Append("]}");
                }
                else if ("match".Equals(op))
                {
                    sb.Append("{\"r\":[");
                    var cases = req.TryGetValue("cases", out var co) && co is List<object> cl ? cl : new List<object>();
                    for (int k = 0; k < cases.Count; k++)
                    {
                        if (k > 0) sb.Append(',');
                        object r;
                        try { r = Run((Dictionary<string, object>)cases[k]); }
                        catch (Exception e) { r = "err:runtime:harness:" + Trunc(e.ToString()); }
                        if (r is Raw raw) sb.Append(raw.Json); else Q(sb, (string)r);
                    }
                    sb.Append("]}");
                }
                else sb.Append("{\"error\":\"unknown op\"}");
            }
            catch (Exception e)
            {
                sb.Clear(); sb.Append("{\"error\":"); Q(sb, "bad json: " + e.Message); sb.Append('}');
            }
            stdout.Write(sb.Append('\n').ToString());
            stdout.Flush();
        }
        return 0;
    }
}
