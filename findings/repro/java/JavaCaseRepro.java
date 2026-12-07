import java.util.regex.*;

// Minimal reproducers for CASE_INSENSITIVE|UNICODE_CASE (java.util.regex public API only).
public class JavaCaseRepro {
    static void t(String label, String re, int flags, String s) {
        System.out.println(label + " Pattern.compile(" + re + ").matcher(" + s + ").matches() = "
                + Pattern.compile(re, flags).matcher(s).matches());
    }
    public static void main(String[] a) {
        System.out.println("java.runtime.version=" + System.getProperty("java.runtime.version"));
        int CI = Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE;
        int UCC = Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CHARACTER_CLASS;
        // CaseFolding.txt (C+S, default/non-Turkic): I<->i only; U+0130 folds (F) to "i̇", U+0131 has no folding.
        t("A1 CI ", "I", CI, "ı");     // expected false (only a T mapping)
        t("A2 CI ", "i", CI, "İ");     // expected false
        t("A3 CI ", "[a-z]", CI, "İ"); // expected false
        t("A4 CI ", "(.)\\1", CI, "Iı"); // expected false
        // 1E9E; S; 00DF  -> simple case folding makes U+1E9E and U+00DF equivalent
        t("B1 CI ", "ß", CI, "ẞ");  // expected true
        t("B2 UCC", "ß", UCC, "ẞ"); // expected true (UNICODE_CHARACTER_CLASS implies UNICODE_CASE)
        t("B3 CI ", "ẞ", CI, "ß");
        t("B4 UCC", "ẞ", UCC, "ß");
        t("B5 UCC", "[ß]", UCC, "ẞ");
        t("B6 UCC", "xß", UCC, "xẞ");
        // range classes (CaseFolding.txt: 212A; C; 006B   2126; C; 03C9   03F4; C; 03B8)
        t("C1 CI ", "[A-Z]", CI, "K");             // expected true (KELVIN SIGN folds to k)
        t("C2 CI ", "[K]", CI, "K");               // single-char class, for comparison
        t("C3 CI ", "[Α-Ω]", CI, "Ω");   // expected true (OHM SIGN folds to omega)
        t("C4 CI ", "[Α-Ω]", CI, "ϴ");   // expected true (GREEK CAPITAL THETA SYMBOL folds to theta)
        t("C5 CI ", "[Α-Ω]", CI, "ω");   // control: small omega
    }
}
