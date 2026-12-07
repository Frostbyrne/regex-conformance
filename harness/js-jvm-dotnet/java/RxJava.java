// java.util.regex harness (PROTOCOL.md). Single file, no dependencies; built with the pinned Temurin 21 JDK.
// Offsets converted from UTF-16 units to code points. fullmatch = Matcher.matches(); findall = find() loop
// (advancing one code point after an empty match).
// A deadline-checking CharSequence wrapper turns runaway matches into "err:timeout" (default 10 s per case).
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.regex.*;

public class RxJava {
    static final Map<String, Integer> FLAGS = new LinkedHashMap<>();
    static {
        FLAGS.put("i", Pattern.CASE_INSENSITIVE);
        FLAGS.put("u", Pattern.UNICODE_CASE);
        FLAGS.put("ucc", Pattern.UNICODE_CHARACTER_CLASS);
        FLAGS.put("m", Pattern.MULTILINE);
        FLAGS.put("s", Pattern.DOTALL);
        FLAGS.put("x", Pattern.COMMENTS);
        FLAGS.put("unixlines", Pattern.UNIX_LINES);
    }
    static long timeoutMs = 10000;

    static final class TimeoutException extends RuntimeException {
        TimeoutException() { super(null, null, false, false); }
    }

    static final class Deadline implements CharSequence {
        final String s; final long deadline; int n;
        Deadline(String s, long deadline) { this.s = s; this.deadline = deadline; }
        public char charAt(int i) {
            if ((++n & 0xFFFF) == 0 && System.nanoTime() > deadline) throw new TimeoutException();
            return s.charAt(i);
        }
        public int length() { return s.length(); }
        public CharSequence subSequence(int a, int b) { return new Deadline(s.substring(a, b), deadline); }
        public String toString() { return s; }
    }

    static String unicodeVersion() {
        // Probe characters first assigned in successive Unicode versions.
        int[][] probes = {{0x2FFC, 151}, {0x1C89, 160}, {0x088F, 170}, {0x0558, 180}};
        String v = "15.0";
        for (int[] p : probes) {
            if (Character.getType(p[0]) != Character.UNASSIGNED)
                v = (p[1] / 10) + "." + (p[1] % 10);
        }
        return v + ".0";
    }

    static Object run(Map<String, Object> c) {
        int fl = 0;
        @SuppressWarnings("unchecked") List<Object> flags = (List<Object>) c.getOrDefault("flags", List.of());
        for (Object f : flags) {
            Integer b = FLAGS.get((String) f);
            if (b == null) return "err:unsupported flag " + f;
            fl |= b;
        }
        String re = (String) c.get("re"), s = (String) c.get("s");
        String mode = (String) c.getOrDefault("mode", "search");
        Pattern p;
        try {
            p = Pattern.compile(re, fl);
        } catch (PatternSyntaxException e) {
            return "err:compile:" + trunc(e.getDescription() + " near index " + e.getIndex());
        } catch (Throwable e) {
            return "err:compile:" + trunc(e.getClass().getSimpleName() + ":" + e.getMessage());
        }
        try {
            Matcher m = p.matcher(new Deadline(s, System.nanoTime() + timeoutMs * 1_000_000L));
            List<int[]> spans = new ArrayList<>();
            List<int[]> groups = new ArrayList<>();
            boolean first = true;
            if (mode.equals("fullmatch")) {
                if (m.matches()) record(m, spans, groups, true);
            } else if (mode.equals("findall")) {
                // Native find() advances one UTF-16 unit after an empty match, which can land between the halves
                // of a surrogate pair. Per PROTOCOL.md we advance one code point instead (find(int) resets the
                // matcher, so \\G differs only in that rare case).
                boolean ok = m.find();
                while (ok) {
                    record(m, spans, groups, first); first = false;
                    int e = m.end();
                    if (m.start() == e && e + 1 < s.length() && Character.isHighSurrogate(s.charAt(e))
                            && Character.isLowSurrogate(s.charAt(e + 1))) {
                        ok = e + 2 <= s.length() && m.find(e + 2);
                    } else ok = m.find();
                }
            } else {
                if (m.find()) record(m, spans, groups, true);
            }
            int[] cp = cpMap(s);
            StringBuilder sb = new StringBuilder("{\"m\":[");
            for (int k = 0; k < spans.size(); k++) {
                if (k > 0) sb.append(',');
                sb.append('[').append(cp[spans.get(k)[0]]).append(',').append(cp[spans.get(k)[1]]).append(']');
            }
            sb.append("],\"groups\":[");
            for (int k = 0; k < groups.size(); k++) {
                if (k > 0) sb.append(',');
                int[] g = groups.get(k);
                if (g == null) sb.append("null");
                else sb.append('[').append(cp[g[0]]).append(',').append(cp[g[1]]).append(']');
            }
            sb.append("]}");
            return new Raw(sb.toString());
        } catch (TimeoutException e) {
            return "err:timeout";
        } catch (StackOverflowError e) {
            return "err:runtime:StackOverflowError";
        } catch (Throwable e) {
            return "err:runtime:" + trunc(e.getClass().getSimpleName() + ":" + e.getMessage());
        }
    }

    static void record(Matcher m, List<int[]> spans, List<int[]> groups, boolean first) {
        spans.add(new int[]{m.start(), m.end()});
        if (first) for (int g = 1; g <= m.groupCount(); g++)
            groups.add(m.start(g) < 0 ? null : new int[]{m.start(g), m.end(g)});
    }

    static int[] cpMap(String s) {
        int[] map = new int[s.length() + 1];
        int cp = 0;
        for (int i = 0; i < s.length(); i++) {
            map[i] = cp;
            if (Character.isHighSurrogate(s.charAt(i)) && i + 1 < s.length() && Character.isLowSurrogate(s.charAt(i + 1))) {
                map[++i] = cp;
            }
            cp++;
        }
        map[s.length()] = cp;
        return map;
    }

    static String trunc(String s) { return s == null ? "null" : (s.length() > 200 ? s.substring(0, 200) : s); }

    record Raw(String json) {}

    // ---- minimal JSON ----
    static final class P {
        final String t; int i;
        P(String t) { this.t = t; }
        void ws() { while (i < t.length() && " \t\r\n".indexOf(t.charAt(i)) >= 0) i++; }
        Object val() {
            ws();
            char c = t.charAt(i);
            if (c == '{') {
                i++; Map<String, Object> m = new LinkedHashMap<>(); ws();
                if (t.charAt(i) == '}') { i++; return m; }
                while (true) {
                    ws(); String k = str(); ws(); expect(':'); m.put(k, val()); ws();
                    if (t.charAt(i) == ',') { i++; continue; }
                    expect('}'); return m;
                }
            } else if (c == '[') {
                i++; List<Object> l = new ArrayList<>(); ws();
                if (t.charAt(i) == ']') { i++; return l; }
                while (true) {
                    l.add(val()); ws();
                    if (t.charAt(i) == ',') { i++; continue; }
                    expect(']'); return l;
                }
            } else if (c == '"') return str();
            else if (t.startsWith("true", i)) { i += 4; return Boolean.TRUE; }
            else if (t.startsWith("false", i)) { i += 5; return Boolean.FALSE; }
            else if (t.startsWith("null", i)) { i += 4; return null; }
            else {
                int j = i;
                while (i < t.length() && "+-0123456789.eE".indexOf(t.charAt(i)) >= 0) i++;
                if (j == i) throw new IllegalArgumentException("bad json at " + i);
                return Double.parseDouble(t.substring(j, i));
            }
        }
        void expect(char c) { if (t.charAt(i) != c) throw new IllegalArgumentException("expected " + c + " at " + i); i++; }
        String str() {
            expect('"');
            StringBuilder sb = new StringBuilder();
            while (true) {
                char c = t.charAt(i++);
                if (c == '"') return sb.toString();
                if (c != '\\') { sb.append(c); continue; }
                char e = t.charAt(i++);
                switch (e) {
                    case 'n': sb.append('\n'); break;
                    case 't': sb.append('\t'); break;
                    case 'r': sb.append('\r'); break;
                    case 'b': sb.append('\b'); break;
                    case 'f': sb.append('\f'); break;
                    case 'u': sb.append((char) Integer.parseInt(t.substring(i, i + 4), 16)); i += 4; break;
                    default: sb.append(e);
                }
            }
        }
    }

    static void q(StringBuilder sb, String s) {
        sb.append('"');
        for (int k = 0; k < s.length(); k++) {
            char c = s.charAt(k);
            if (c == '"' || c == '\\') sb.append('\\').append(c);
            else if (c < 0x20 || c > 0x7e) sb.append(String.format("\\u%04x", (int) c));
            else sb.append(c);
        }
        sb.append('"');
    }

    public static void main(String[] args) throws IOException {
        String to = System.getenv("RX_TIMEOUT_MS");
        if (to != null) timeoutMs = Long.parseLong(to);
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        PrintStream out = new PrintStream(new FileOutputStream(FileDescriptor.out), false, StandardCharsets.UTF_8);
        String impl = "java.util.regex " + System.getProperty("java.vendor.version", "") + " (java.runtime.version "
                + System.getProperty("java.runtime.version") + "; Unicode " + unicodeVersion() + ")";
        String line;
        while ((line = in.readLine()) != null) {
            line = line.strip();
            if (line.isEmpty()) continue;
            StringBuilder sb = new StringBuilder();
            try {
                @SuppressWarnings("unchecked") Map<String, Object> req = (Map<String, Object>) new P(line).val();
                Object op = req.get("op");
                if ("info".equals(op)) {
                    sb.append("{\"impl\":"); q(sb, impl); sb.append(",\"flags\":[");
                    List<String> fs = new ArrayList<>(FLAGS.keySet()); Collections.sort(fs);
                    for (int k = 0; k < fs.size(); k++) { if (k > 0) sb.append(','); q(sb, fs.get(k)); }
                    sb.append("]}");
                } else if ("match".equals(op)) {
                    sb.append("{\"r\":[");
                    @SuppressWarnings("unchecked") List<Object> cases = (List<Object>) req.getOrDefault("cases", List.of());
                    for (int k = 0; k < cases.size(); k++) {
                        if (k > 0) sb.append(',');
                        Object r;
                        try {
                            @SuppressWarnings("unchecked") Map<String, Object> cm = (Map<String, Object>) cases.get(k);
                            r = run(cm);
                        } catch (Throwable e) {
                            r = "err:runtime:harness:" + trunc(String.valueOf(e));
                        }
                        if (r instanceof Raw raw) sb.append(raw.json()); else q(sb, (String) r);
                    }
                    sb.append("]}");
                } else sb.append("{\"error\":\"unknown op\"}");
            } catch (Throwable e) {
                sb.setLength(0);
                sb.append("{\"error\":"); q(sb, "bad json: " + e); sb.append('}');
            }
            out.print(sb.append('\n'));
            out.flush();
        }
    }
}
