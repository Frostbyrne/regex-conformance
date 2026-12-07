// fancy-regex 0.21.0: a case-insensitive backreference fails when the captured character and its simple-case-fold
// partner have different UTF-8 lengths (K U+004B / KELVIN SIGN U+212A, s / LONG S U+017F, ß / U+1E9E, ...).
// The backref_fold option (PR #338) documents the default as "Unicode simple case folding".
use fancy_regex::Regex;

fn main() {
    let re = Regex::new(r"(?i)(.)\1").unwrap();
    let pairs = [
        ("K\u{212A}", "K + KELVIN SIGN (1 vs 3 bytes)"),
        ("\u{212A}K", "KELVIN SIGN + K"),
        ("s\u{017F}", "s + LONG S (1 vs 2 bytes)"),
        ("\u{00DF}\u{1E9E}", "sharp s + CAPITAL SHARP S (2 vs 3 bytes)"),
        ("\u{03A9}\u{2126}", "OMEGA + OHM SIGN (2 vs 3 bytes)"),
        ("Kk", "control: K + k (1 vs 1 byte)"),
        ("\u{0394}\u{03B4}", "control: DELTA + delta (2 vs 2 bytes)"),
    ];
    for (s, what) in pairs {
        println!("{:42} is_match = {}", what, re.is_match(s).unwrap());
    }
    // the same equivalence is honoured for a literal, so this is specific to backreferences
    println!("{:42} is_match = {}", "control: (?i)K vs KELVIN SIGN (literal)", Regex::new(r"(?i)K").unwrap().is_match("\u{212A}").unwrap());
}
