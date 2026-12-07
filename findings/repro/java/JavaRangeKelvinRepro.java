import java.util.regex.Pattern;

// java.util.regex, CASE_INSENSITIVE|UNICODE_CASE: an UPPERCASE range class misses characters whose lowercase mapping
// falls outside the range, although the equivalent single-character class matches them.
// Reproduces on Temurin 21.0.13.1 and 27.0.1.1 (latest GA, 2026-11-17).
public class JavaRangeKelvinRepro {
    public static void main(String[] args) {
        int f = Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE;
        System.out.println(System.getProperty("java.runtime.version"));
        System.out.println("[K]   vs U+212A KELVIN SIGN: " + Pattern.compile("[K]", f).matcher("K").matches());     // true
        System.out.println("[J-L] vs U+212A KELVIN SIGN: " + Pattern.compile("[J-L]", f).matcher("K").matches());   // false (expected true)
        System.out.println("[A-Z] vs U+212A KELVIN SIGN: " + Pattern.compile("[A-Z]", f).matcher("K").matches());   // false (expected true)
        System.out.println("[a-z] vs U+212A KELVIN SIGN: " + Pattern.compile("[a-z]", f).matcher("K").matches());   // true
        System.out.println("[Ω]   vs U+2126 OHM SIGN:   " + Pattern.compile("[Ω]", f).matcher("Ω").matches()); // true
        System.out.println("[Α-Ω] vs U+2126 OHM SIGN: " + Pattern.compile("[Α-Ω]", f).matcher("Ω").matches()); // false (expected true)
        System.out.println("[Α-Ω] vs U+03F4 THETA SYMBOL: " + Pattern.compile("[Α-Ω]", f).matcher("ϴ").matches()); // false (expected true)
    }
}
