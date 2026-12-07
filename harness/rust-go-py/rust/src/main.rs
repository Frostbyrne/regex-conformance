//! Harness for the Rust `regex` crate (argv[1] == "regex") and `fancy-regex` (argv[1] == "fancy").
//! JSON lines in/out per ../../../PROTOCOL.md.  Byte offsets are converted to code point offsets.
//!
//! fullmatch: there is no native full-match API, so the pattern is first compiled as given (so that its own
//! syntax errors are reported) and then compiled again as `\A(?:PATTERN)\z` (a newline is inserted before the
//! closing paren under flag `x`, so a trailing `#` comment cannot swallow it).
use serde_json::{json, Value};
use std::io::{BufRead, Write};
use std::panic::{catch_unwind, AssertUnwindSafe};

const REGEX_VER: &str = "1.13.2";
const REGEX_SYNTAX_VER: &str = "0.8.12";
const REGEX_AUTOMATA_VER: &str = "0.4.19";
const FANCY_VER: &str = "0.21.0";
// regex-syntax 0.8.12 src/unicode_tables/*.rs headers: "Unicode version: 16.0.0."
const UNICODE_VER: &str = "16.0.0";
const FLAGS: &[&str] = &["crlf", "i", "m", "s", "u", "x"];
const SIZE_LIMIT: usize = 64 << 20;
const BACKTRACK_LIMIT: usize = 10_000_000;
// Sentinel substituted for lone surrogates (not representable in a Rust str); such cases get an error.
const LONE: char = '\u{10FFFE}';
// Set by sanitize() when the current request line actually contained a lone-surrogate escape, so a genuine
// U+10FFFE (a noncharacter that the corpus samples) is not mistaken for the sentinel.
static LINE_HAD_LONE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

#[derive(Clone, Copy, PartialEq)]
enum Eng {
    Regex,
    Fancy,
}

struct Opts {
    i: bool,
    m: bool,
    s: bool,
    x: bool,
    crlf: bool,
}

enum Re {
    R(regex::Regex),
    F(fancy_regex::Regex),
}

fn compile(eng: Eng, pat: &str, o: &Opts) -> Result<Re, String> {
    match eng {
        Eng::Regex => regex::RegexBuilder::new(pat)
            .case_insensitive(o.i)
            .multi_line(o.m)
            .dot_matches_new_line(o.s)
            .ignore_whitespace(o.x)
            .crlf(o.crlf)
            .unicode(true)
            .size_limit(SIZE_LIMIT)
            .dfa_size_limit(SIZE_LIMIT)
            .build()
            .map(Re::R)
            .map_err(|e| e.to_string()),
        Eng::Fancy => fancy_regex::RegexBuilder::new(pat)
            .case_insensitive(o.i)
            .multi_line(o.m)
            .dot_matches_new_line(o.s)
            .ignore_whitespace(o.x)
            .crlf(o.crlf)
            .backtrack_limit(BACKTRACK_LIMIT)
            .delegate_size_limit(SIZE_LIMIT)
            .delegate_dfa_size_limit(SIZE_LIMIT)
            .build()
            .map(Re::F)
            .map_err(|e| e.to_string()),
    }
}

/// byte offset -> code point offset table (valid at char boundaries and at len)
fn cp_table(s: &str) -> Vec<u32> {
    let mut t = vec![0u32; s.len() + 1];
    let mut n = 0u32;
    for (b, _) in s.char_indices() {
        t[b] = n;
        n += 1;
    }
    t[s.len()] = n;
    t
}

type Span = Option<(usize, usize)>;

/// returns (all match spans, groups of first match) in byte offsets
fn exec(re: &Re, s: &str, all: bool) -> Result<(Vec<(usize, usize)>, Vec<Span>), String> {
    let mut ms = Vec::new();
    let mut groups = Vec::new();
    match re {
        Re::R(r) => {
            for (k, c) in r.captures_iter(s).enumerate() {
                let m0 = c.get(0).unwrap();
                ms.push((m0.start(), m0.end()));
                if k == 0 {
                    groups = (1..c.len()).map(|g| c.get(g).map(|m| (m.start(), m.end()))).collect();
                }
                if !all {
                    break;
                }
            }
        }
        Re::F(r) => {
            for (k, c) in r.captures_iter(s).enumerate() {
                let c = c.map_err(|e| e.to_string())?;
                let m0 = c.get(0).unwrap();
                ms.push((m0.start(), m0.end()));
                if k == 0 {
                    groups = (1..c.len()).map(|g| c.get(g).map(|m| (m.start(), m.end()))).collect();
                }
                if !all {
                    break;
                }
            }
        }
    }
    Ok((ms, groups))
}

fn run_case(eng: Eng, c: &Value) -> Value {
    let pat = match c.get("re").and_then(Value::as_str) {
        Some(p) => p,
        None => return json!("err:runtime:missing re"),
    };
    let s = c.get("s").and_then(Value::as_str).unwrap_or("");
    let mode = c.get("mode").and_then(Value::as_str).unwrap_or("search");
    let mut o = Opts { i: false, m: false, s: false, x: false, crlf: false };
    if let Some(fl) = c.get("flags").and_then(Value::as_array) {
        for f in fl {
            match f.as_str().unwrap_or("") {
                "i" => o.i = true,
                "m" => o.m = true,
                "s" => o.s = true,
                "x" => o.x = true,
                "crlf" => o.crlf = true,
                "u" => {}
                other => return json!(format!("err:unsupported flag {}", other)),
            }
        }
    }
    if LINE_HAD_LONE.load(std::sync::atomic::Ordering::Relaxed) && (pat.contains(LONE) || s.contains(LONE)) {
        return json!("err:runtime:lone surrogate not representable in UTF-8 (harness limitation)");
    }
    let re = match compile(eng, pat, &o) {
        Ok(r) => r,
        Err(e) => return json!(format!("err:compile:{}", e)),
    };
    let (re, all) = match mode {
        "search" => (re, false),
        "findall" => (re, true),
        "fullmatch" => {
            let w = format!("\\A(?:{}{})\\z", pat, if o.x { "\n" } else { "" });
            match compile(eng, &w, &o) {
                Ok(r) => (r, false),
                Err(e) => return json!(format!("err:compile:fullmatch-wrap:{}", e)),
            }
        }
        m => return json!(format!("err:runtime:unknown mode {}", m)),
    };
    match exec(&re, s, all) {
        Ok((ms, gs)) => {
            let t = cp_table(s);
            let m: Vec<Value> = ms.iter().map(|&(a, b)| json!([t[a], t[b]])).collect();
            let g: Vec<Value> = if ms.is_empty() {
                vec![]
            } else {
                gs.iter()
                    .map(|sp| match sp {
                        Some((a, b)) => json!([t[*a], t[*b]]),
                        None => Value::Null,
                    })
                    .collect()
            };
            json!({"m": m, "groups": g})
        }
        Err(e) => json!(format!("err:runtime:{}", e)),
    }
}

/// Replace JSON \uXXXX escapes of lone surrogates by the sentinel escape so serde_json accepts the line.
fn sanitize(line: &str) -> std::borrow::Cow<'_, str> {
    LINE_HAD_LONE.store(false, std::sync::atomic::Ordering::Relaxed);
    if !line.contains("\\u") {
        return line.into();
    }
    let b = line.as_bytes();
    let hex = |i: usize| -> Option<u32> {
        if i + 6 <= b.len() && b[i] == b'\\' && b[i + 1] == b'u' {
            u32::from_str_radix(std::str::from_utf8(&b[i + 2..i + 6]).ok()?, 16).ok()
        } else {
            None
        }
    };
    let mut out = String::with_capacity(line.len());
    let mut changed = false;
    let mut i = 0;
    let mut last = 0;
    while i < b.len() {
        if b[i] == b'\\' {
            if let Some(v) = hex(i) {
                let lone = if (0xD800..0xDC00).contains(&v) {
                    !matches!(hex(i + 6), Some(w) if (0xDC00..0xE000).contains(&w))
                } else {
                    (0xDC00..0xE000).contains(&v)
                };
                if lone {
                    out.push_str(&line[last..i]);
                    out.push_str("\\udbff\\udffe"); // U+10FFFE
                    changed = true;
                    i += 6;
                    last = i;
                    continue;
                }
                i += if (0xD800..0xDC00).contains(&v) { 12 } else { 6 };
                continue;
            }
            i += 2; // other escape (incl. \\)
            continue;
        }
        i += 1;
    }
    if !changed {
        return line.into();
    }
    LINE_HAD_LONE.store(true, std::sync::atomic::Ordering::Relaxed);
    out.push_str(&line[last..]);
    out.into()
}

fn serve(eng: Eng) {
    let impl_name = match eng {
        Eng::Regex => format!(
            "rust-regex {} (regex-automata {}, regex-syntax {}; Unicode {})",
            REGEX_VER, REGEX_AUTOMATA_VER, REGEX_SYNTAX_VER, UNICODE_VER
        ),
        Eng::Fancy => format!(
            "fancy-regex {} (delegating to regex-automata {} / regex-syntax {}; Unicode {})",
            FANCY_VER, REGEX_AUTOMATA_VER, REGEX_SYNTAX_VER, UNICODE_VER
        ),
    };
    let stdin = std::io::stdin();
    let stdout = std::io::stdout();
    let mut out = stdout.lock();
    for line in stdin.lock().lines() {
        let line = match line {
            Ok(l) => l,
            Err(_) => break,
        };
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let resp = match serde_json::from_str::<Value>(&sanitize(line)) {
            Err(e) => json!({"error": format!("bad json: {}", e)}),
            Ok(req) => match req.get("op").and_then(Value::as_str) {
                Some("info") => json!({"impl": impl_name, "flags": FLAGS}),
                Some("match") => {
                    let empty = vec![];
                    let cases = req.get("cases").and_then(Value::as_array).unwrap_or(&empty);
                    let r: Vec<Value> = cases
                        .iter()
                        .map(|c| {
                            catch_unwind(AssertUnwindSafe(|| run_case(eng, c)))
                                .unwrap_or_else(|_| json!("err:runtime:panic"))
                        })
                        .collect();
                    json!({ "r": r })
                }
                _ => json!({"error": "unknown op"}),
            },
        };
        let _ = writeln!(out, "{}", resp);
        let _ = out.flush();
    }
}

fn main() {
    let eng = match std::env::args().nth(1).as_deref() {
        Some("regex") => Eng::Regex,
        Some("fancy") => Eng::Fancy,
        _ => {
            eprintln!("usage: rx_harness regex|fancy");
            std::process::exit(2)
        }
    };
    std::panic::set_hook(Box::new(|_| {}));
    // big stack: fancy-regex's parser/compiler and regex-syntax are recursive
    let h = std::thread::Builder::new().stack_size(256 << 20).spawn(move || serve(eng)).unwrap();
    let _ = h.join();
}
