import java.util.regex.*;

// Minimal reproducers, java.util.regex public API only.
public class JavaBoundRepro {
    static void show(String label, String re, int flags, String s) {
        Matcher m = Pattern.compile(re, flags).matcher(s);
        StringBuilder sb = new StringBuilder();
        while (m.find()) sb.append("[").append(m.start()).append(",").append(m.end()).append(")");
        System.out.println(label + " /" + re + "/ on " + esc(s) + " -> " + (sb.length() == 0 ? "no match" : sb));
    }
    static String esc(String s) {
        StringBuilder b = new StringBuilder("\"");
        for (int i = 0; i < s.length(); ) { int c = s.codePointAt(i); i += Character.charCount(c);
            if (c < 0x80) b.appendCodePoint(c); else b.append(String.format("\\u{%X}", c)); }
        return b.append("\"").toString();
    }
    public static void main(String[] a) {
        System.out.println("java.version=" + System.getProperty("java.version") + " runtime=" + System.getProperty("java.runtime.version"));
        int UCC = Pattern.UNICODE_CHARACTER_CLASS;
        // 1. \B between a word char and an astral non-word char (UTF-16 indices; d at 5, emoji at 6..7)
        show("1a UCC", "\\B", UCC, "😀word😀");
        show("1b UCC", "d\\B", UCC, "word😀");
        show("1c UCC", "d\\b", UCC, "word😀");
        show("1d dflt", "d\\B", 0, "word😀");
        show("1e dflt", "d\\b", 0, "word😀");
        show("1f UCC", "d\\b", UCC, "word☃");        // BMP non-word char for comparison
        show("1g UCC", "\\b\\w", UCC, "😀x");   // astral non-word BEFORE a word char
        show("1h UCC", "\\w\\b", UCC, "x😀");
        show("1i UCC", "\\w\\b", UCC, "x𐀀");  // U+10000 LINEAR B SYLLABLE B008 A (Lo, a word char)
        // 2. \b vs combining marks with default (ASCII) \w
        show("2a dflt", "\\b.", 0, "été");
        show("2b dflt", "\\w", 0, "été");
    }
}
