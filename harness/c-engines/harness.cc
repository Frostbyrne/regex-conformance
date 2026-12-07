// c-engines harness: one binary, engine selected by argv[1]:
//   pcre2-utf  PCRE2 8-bit, JIT off; flags applied literally (u -> PCRE2_UTF, ucp -> PCRE2_UCP)
//   pcre2-ucp  same, but "u" implies PCRE2_UTF|PCRE2_UCP
//   onig       Oniguruma, ONIG_SYNTAX_RUBY, ONIG_ENCODING_UTF8
//   icu        ICU4C uregex (UTF-16)
//   re2        RE2 C++ API (UTF-8)
// Protocol: see ../../PROTOCOL.md. JSON lines in/out, flush per line. Offsets in code points.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <map>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

#define PCRE2_CODE_UNIT_WIDTH 8
#include <pcre2.h>
#define ONIG_ESCAPE_UCHAR_COLLISION 1
#include <oniguruma.h>
#include <unicode/uregex.h>
#include <unicode/uchar.h>
#include <unicode/uversion.h>
#include <unicode/ustring.h>
#include <re2/re2.h>

// ---------------------------------------------------------------- minimal JSON
struct J {
  enum T { NUL, BOOL, NUM, STR, ARR, OBJ } t = NUL;
  bool b = false; double n = 0; std::string s;
  std::vector<J> a; std::map<std::string, J> o;
  const J* get(const std::string& k) const { auto it = o.find(k); return it == o.end() ? nullptr : &it->second; }
};
struct P {
  const std::string& x; size_t i = 0;
  explicit P(const std::string& s) : x(s) {}
  void ws() { while (i < x.size() && (x[i] == ' ' || x[i] == '\t' || x[i] == '\n' || x[i] == '\r')) i++; }
  [[noreturn]] void fail(const char* m) { throw std::runtime_error(m); }
  static void put(std::string& out, uint32_t c) {  // WTF-8 (lone surrogates encoded as 3 bytes)
    if (c < 0x80) out += (char)c;
    else if (c < 0x800) { out += (char)(0xC0 | (c >> 6)); out += (char)(0x80 | (c & 63)); }
    else if (c < 0x10000) { out += (char)(0xE0 | (c >> 12)); out += (char)(0x80 | ((c >> 6) & 63)); out += (char)(0x80 | (c & 63)); }
    else { out += (char)(0xF0 | (c >> 18)); out += (char)(0x80 | ((c >> 12) & 63)); out += (char)(0x80 | ((c >> 6) & 63)); out += (char)(0x80 | (c & 63)); }
  }
  uint32_t hex4() {
    if (i + 4 > x.size()) fail("bad \\u");
    uint32_t v = 0;
    for (int k = 0; k < 4; k++) {
      char c = x[i++]; v <<= 4;
      if (c >= '0' && c <= '9') v |= c - '0'; else if (c >= 'a' && c <= 'f') v |= c - 'a' + 10;
      else if (c >= 'A' && c <= 'F') v |= c - 'A' + 10; else fail("bad hex");
    }
    return v;
  }
  std::string str() {
    if (x[i] != '"') fail("expected string");
    i++; std::string out;
    while (true) {
      if (i >= x.size()) fail("unterminated string");
      char c = x[i++];
      if (c == '"') break;
      if (c != '\\') { out += c; continue; }
      if (i >= x.size()) fail("bad escape");
      char e = x[i++];
      switch (e) {
        case '"': out += '"'; break; case '\\': out += '\\'; break; case '/': out += '/'; break;
        case 'b': out += '\b'; break; case 'f': out += '\f'; break; case 'n': out += '\n'; break;
        case 'r': out += '\r'; break; case 't': out += '\t'; break;
        case 'u': {
          uint32_t c1 = hex4();
          if (c1 >= 0xD800 && c1 < 0xDC00 && i + 1 < x.size() && x[i] == '\\' && x[i + 1] == 'u') {
            size_t save = i; i += 2; uint32_t c2 = hex4();
            if (c2 >= 0xDC00 && c2 < 0xE000) { put(out, 0x10000 + ((c1 - 0xD800) << 10) + (c2 - 0xDC00)); break; }
            i = save;
          }
          put(out, c1); break;
        }
        default: fail("bad escape");
      }
    }
    return out;
  }
  J val() {
    ws(); if (i >= x.size()) fail("eof");
    J v; char c = x[i];
    if (c == '{') {
      v.t = J::OBJ; i++; ws();
      if (x[i] == '}') { i++; return v; }
      while (true) {
        ws(); std::string k = str(); ws(); if (x[i] != ':') fail("expected :"); i++;
        v.o[k] = val(); ws();
        if (x[i] == ',') { i++; continue; } if (x[i] == '}') { i++; break; } fail("expected , or }");
      }
    } else if (c == '[') {
      v.t = J::ARR; i++; ws();
      if (x[i] == ']') { i++; return v; }
      while (true) {
        v.a.push_back(val()); ws();
        if (x[i] == ',') { i++; continue; } if (x[i] == ']') { i++; break; } fail("expected , or ]");
      }
    } else if (c == '"') { v.t = J::STR; v.s = str(); }
    else if (x.compare(i, 4, "true") == 0) { v.t = J::BOOL; v.b = true; i += 4; }
    else if (x.compare(i, 5, "false") == 0) { v.t = J::BOOL; i += 5; }
    else if (x.compare(i, 4, "null") == 0) { i += 4; }
    else { size_t st = i; while (i < x.size() && strchr("+-0123456789.eE", x[i])) i++; if (st == i) fail("bad value"); v.t = J::NUM; v.n = atof(x.substr(st, i - st).c_str()); }
    return v;
  }
};
static std::string jstr(const std::string& s) {  // escape; invalid UTF-8 bytes become U+FFFD
  std::string o = "\"";
  for (size_t i = 0; i < s.size(); i++) {
    unsigned char c = s[i];
    if (c == '"') o += "\\\""; else if (c == '\\') o += "\\\\";
    else if (c < 0x20) { char b[8]; snprintf(b, sizeof b, "\\u%04x", c); o += b; }
    else if (c < 0x80) o += (char)c;
    else {
      int n = c >= 0xF8 ? -1 : c >= 0xF0 ? 3 : c >= 0xE0 ? 2 : c >= 0xC2 ? 1 : -1;
      bool ok = n > 0 && i + n < s.size() + 1;
      uint32_t v = n > 0 ? (c & (0x3F >> n)) : 0;
      if (ok) for (int k = 1; k <= n; k++) { if (i + k >= s.size() || ((unsigned char)s[i + k] & 0xC0) != 0x80) { ok = false; break; } v = (v << 6) | (s[i + k] & 63); }
      if (ok && ((n == 2 && v < 0x800) || (n == 3 && (v < 0x10000 || v > 0x10FFFF)))) ok = false;
      if (ok && v >= 0xD800 && v < 0xE000) { char b[8]; snprintf(b, sizeof b, "\\u%04x", v); o += b; i += n; }  // lone surrogate (WTF-8)
      else if (ok) { o.append(s, i, n + 1); i += n; } else o += "\xEF\xBF\xBD";
    }
  }
  return o + "\"";
}

// ---------------------------------------------------------------- helpers
static std::vector<long> cp_index(const std::string& s) {  // byte offset -> code point index, -1 mid-char
  std::vector<long> m(s.size() + 1, -1); long cp = 0;
  for (size_t i = 0; i < s.size(); i++) {
    if (((unsigned char)s[i] & 0xC0) != 0x80) m[i] = cp++;
  }
  m[s.size()] = cp; return m;
}
static size_t next_cp(const std::string& s, size_t i) {
  i++; while (i < s.size() && ((unsigned char)s[i] & 0xC0) == 0x80) i++; return i;
}
struct Span { long s, e; };
struct Res { std::vector<Span> m; std::vector<std::pair<long, long>> groups; bool have_groups = false; };
struct Err { std::string msg; };

static std::string emit(const Res& r) {
  std::string o = "{\"m\":[";
  for (size_t k = 0; k < r.m.size(); k++) { if (k) o += ","; o += "[" + std::to_string(r.m[k].s) + "," + std::to_string(r.m[k].e) + "]"; }
  o += "],\"groups\":[";
  for (size_t k = 0; k < r.groups.size(); k++) {
    if (k) o += ",";
    if (r.groups[k].first < 0) o += "null"; else o += "[" + std::to_string(r.groups[k].first) + "," + std::to_string(r.groups[k].second) + "]";
  }
  return o + "]}";
}

// Generic driver over a byte-offset (UTF-8) engine.
// m(pos, whole, spans) -> true if matched; spans[0] = whole match, spans[g] = group g or {-1,-1}.
template <class F>
static Res run_utf8(const std::string& subj, const std::string& mode, F m) {
  auto idx = cp_index(subj);
  auto cv = [&](long b) -> long {
    if (b < 0) return -1;
    if ((size_t)b > subj.size() || idx[b] < 0) throw Err{"runtime:match offset splits a UTF-8 code point (non-UTF mode)"};
    return idx[b];
  };
  Res r; std::vector<std::pair<long, long>> sp;
  if (mode == "search" || mode == "fullmatch") {
    if (m(0, mode == "fullmatch", sp)) {
      r.m.push_back({cv(sp[0].first), cv(sp[0].second)});
      for (size_t g = 1; g < sp.size(); g++) r.groups.push_back(sp[g].first < 0 ? std::make_pair(-1L, -1L) : std::make_pair(cv(sp[g].first), cv(sp[g].second)));
    }
  } else if (mode == "findall") {
    size_t pos = 0; bool first = true;
    while (pos <= subj.size()) {
      if (!m(pos, false, sp)) break;
      r.m.push_back({cv(sp[0].first), cv(sp[0].second)});
      if (first) { for (size_t g = 1; g < sp.size(); g++) r.groups.push_back(sp[g].first < 0 ? std::make_pair(-1L, -1L) : std::make_pair(cv(sp[g].first), cv(sp[g].second))); first = false; }
      if (sp[0].second == sp[0].first) { if ((size_t)sp[0].second >= subj.size()) break; pos = next_cp(subj, sp[0].second); }
      else pos = sp[0].second;
      if (r.m.size() > 1000000) throw Err{"runtime:too many matches"};
    }
  } else throw Err{"unsupported mode " + mode};
  return r;
}

static std::vector<std::string> flags_of(const J& c) {
  std::vector<std::string> f; if (auto p = c.get("flags")) for (auto& x : p->a) f.push_back(x.s); return f;
}

// ---------------------------------------------------------------- PCRE2
static std::string pcre2_msg(int rc) { PCRE2_UCHAR b[256]; pcre2_get_error_message(rc, b, sizeof b); return (char*)b; }
static Res do_pcre2(const J& c, bool ucp_default) {
  uint32_t opt = 0, extra = 0; bool nl_any = false;
  for (auto& f : flags_of(c)) {
    if (f == "i") opt |= PCRE2_CASELESS; else if (f == "m") opt |= PCRE2_MULTILINE;
    else if (f == "s") opt |= PCRE2_DOTALL; else if (f == "x") opt |= PCRE2_EXTENDED;
    else if (f == "u") opt |= PCRE2_UTF | (ucp_default ? PCRE2_UCP : 0);
    else if (f == "ucp") opt |= PCRE2_UCP;
    else if (f == "turkic") extra |= PCRE2_EXTRA_TURKISH_CASING;
    else if (f == "caseless_restrict") extra |= PCRE2_EXTRA_CASELESS_RESTRICT;
    else if (f == "ext_class") opt |= PCRE2_ALT_EXTENDED_CLASS;
    else if (f == "nl_any") nl_any = true;
    else throw Err{"unsupported flag " + f};
  }
  const std::string& re = c.get("re")->s; const std::string& s = c.get("s")->s;
  pcre2_compile_context* cc = pcre2_compile_context_create(nullptr);
  pcre2_set_compile_extra_options(cc, extra);
  if (nl_any) pcre2_set_newline(cc, PCRE2_NEWLINE_ANY);
  int ec; PCRE2_SIZE eo;
  pcre2_code* code = pcre2_compile((PCRE2_SPTR)re.data(), re.size(), opt, &ec, &eo, cc);
  pcre2_compile_context_free(cc);
  if (!code) throw Err{"compile:" + pcre2_msg(ec) + " at " + std::to_string(eo)};
  std::unique_ptr<pcre2_code, void (*)(pcre2_code*)> guard(code, pcre2_code_free);
  uint32_t ncap = 0; pcre2_pattern_info(code, PCRE2_INFO_CAPTURECOUNT, &ncap);
  pcre2_match_data* md = pcre2_match_data_create_from_pattern(code, nullptr);
  std::unique_ptr<pcre2_match_data, void (*)(pcre2_match_data*)> mg(md, pcre2_match_data_free);
  return run_utf8(s, c.get("mode")->s, [&](size_t pos, bool whole, std::vector<std::pair<long, long>>& sp) {
    // after the first findall call, skip the UTF validity re-check (already done at pos 0)
    uint32_t mo = (whole ? (PCRE2_ANCHORED | PCRE2_ENDANCHORED) : 0) | (pos > 0 ? PCRE2_NO_UTF_CHECK : 0);
    int rc = pcre2_match(code, (PCRE2_SPTR)s.data(), s.size(), pos, mo, md, nullptr);
    if (rc == PCRE2_ERROR_NOMATCH) return false;
    if (rc < 0) throw Err{"runtime:" + pcre2_msg(rc)};
    PCRE2_SIZE* ov = pcre2_get_ovector_pointer(md);
    sp.assign(ncap + 1, {-1, -1});
    for (uint32_t g = 0; g <= ncap && g < pcre2_get_ovector_count(md); g++)
      if (ov[2 * g] != PCRE2_UNSET) sp[g] = {(long)ov[2 * g], (long)ov[2 * g + 1]};
    return true;
  });
}

// ---------------------------------------------------------------- Oniguruma
static Res do_onig(const J& c) {
  OnigOptionType opt = ONIG_OPTION_NONE; bool m = false;
  for (auto& f : flags_of(c)) {
    if (f == "i") opt |= ONIG_OPTION_IGNORECASE;
    else if (f == "s") opt |= ONIG_OPTION_MULTILINE;  // Ruby "multiline" == dotall
    else if (f == "m") m = true;
    else if (f == "x") opt |= ONIG_OPTION_EXTEND;
    else if (f == "u") {}  // always UTF-8
    else throw Err{"unsupported flag " + f};
  }
  // Ruby syntax: ^ and $ are always line anchors; without "m" we request SINGLELINE ($ -> end-of-string, see notes).
  if (!m) opt |= ONIG_OPTION_SINGLELINE;
  const std::string& re = c.get("re")->s; const std::string& s = c.get("s")->s;
  regex_t* reg; OnigErrorInfo ei;
  const OnigUChar* p = (const OnigUChar*)re.data();
  int rc = onig_new(&reg, p, p + re.size(), opt, ONIG_ENCODING_UTF8, ONIG_SYNTAX_RUBY, &ei);
  if (rc != ONIG_NORMAL) { OnigUChar b[ONIG_MAX_ERROR_MESSAGE_LEN]; onig_error_code_to_str(b, rc, &ei); throw Err{std::string("compile:") + (char*)b}; }
  std::unique_ptr<regex_t, void (*)(regex_t*)> g1(reg, onig_free);
  OnigRegion* region = onig_region_new();
  std::unique_ptr<OnigRegion, void (*)(OnigRegion*)> g2(region, [](OnigRegion* r) { onig_region_free(r, 1); });
  int ncap = onig_number_of_captures(reg);
  const OnigUChar* st = (const OnigUChar*)s.data(); const OnigUChar* en = st + s.size();
  return run_utf8(s, c.get("mode")->s, [&](size_t pos, bool whole, std::vector<std::pair<long, long>>& sp) {
    int r;
    if (whole) r = onig_match(reg, st, en, st, region, ONIG_OPTION_MATCH_WHOLE_STRING);
    else r = onig_search(reg, st, en, st + pos, en, region, ONIG_OPTION_NONE);
    if (r == ONIG_MISMATCH) return false;
    if (r < 0) { OnigUChar b[ONIG_MAX_ERROR_MESSAGE_LEN]; onig_error_code_to_str(b, r); throw Err{std::string("runtime:") + (char*)b}; }
    sp.assign(ncap + 1, {-1, -1});
    for (int g = 0; g <= ncap && g < region->num_regs; g++)
      if (region->beg[g] != ONIG_REGION_NOTPOS) sp[g] = {(long)region->beg[g], (long)region->end[g]};
    return true;
  });
}

// ---------------------------------------------------------------- ICU
static std::u16string to16(const std::string& s, std::vector<long>& u16_to_cp) {
  std::u16string o; u16_to_cp.clear(); long cp = 0;
  for (size_t i = 0; i < s.size();) {
    unsigned char c = s[i]; uint32_t v; int n;
    if (c < 0x80) { v = c; n = 1; } else if (c < 0xE0) { v = c & 31; n = 2; } else if (c < 0xF0) { v = c & 15; n = 3; } else { v = c & 7; n = 4; }
    for (int k = 1; k < n; k++) v = (v << 6) | (s[i + k] & 63);
    i += n;
    if (v >= 0x10000) { o += (char16_t)(0xD800 + ((v - 0x10000) >> 10)); o += (char16_t)(0xDC00 + ((v - 0x10000) & 0x3FF)); u16_to_cp.push_back(cp); u16_to_cp.push_back(-1); }
    else { o += (char16_t)v; u16_to_cp.push_back(cp); }  // lone surrogates (WTF-8) pass through as lone units
    cp++;
  }
  u16_to_cp.push_back(cp); return o;
}
static Res do_icu(const J& c) {
  uint32_t fl = 0;
  for (auto& f : flags_of(c)) {
    if (f == "i") fl |= UREGEX_CASE_INSENSITIVE; else if (f == "m") fl |= UREGEX_MULTILINE;
    else if (f == "s") fl |= UREGEX_DOTALL; else if (f == "x") fl |= UREGEX_COMMENTS;
    else if (f == "u") {} else if (f == "unixlines") fl |= UREGEX_UNIX_LINES;
    else if (f == "uword") fl |= UREGEX_UWORD;
    else throw Err{"unsupported flag " + f};
  }
  std::vector<long> dummy, map;
  std::u16string re = to16(c.get("re")->s, dummy), s = to16(c.get("s")->s, map);
  UErrorCode st = U_ZERO_ERROR; UParseError pe;
  URegularExpression* rx = uregex_open((const UChar*)re.data(), re.size(), fl, &pe, &st);
  if (U_FAILURE(st)) throw Err{std::string("compile:") + u_errorName(st) + " at offset " + std::to_string(pe.offset)};
  std::unique_ptr<URegularExpression, void (*)(URegularExpression*)> g(rx, uregex_close);
  uregex_setText(rx, (const UChar*)s.data(), s.size(), &st);
  uregex_setTimeLimit(rx, 5000, &st);  // ICU "steps" (~ms order); reported as err:timeout
  int ng = uregex_groupCount(rx, &st);
  auto cv = [&](int32_t u) -> long { if (u < 0) return -1; long v = map[u]; if (v < 0) throw Err{"runtime:offset splits surrogate pair"}; return v; };
  auto chk = [&]() { if (U_FAILURE(st)) { if (st == U_REGEX_TIME_OUT) throw Err{"timeout"}; throw Err{std::string("runtime:") + u_errorName(st)}; } };
  auto grab = [&](Res& r, bool groups) {
    r.m.push_back({cv(uregex_start(rx, 0, &st)), cv(uregex_end(rx, 0, &st))});
    if (groups) for (int k = 1; k <= ng; k++) { int32_t a = uregex_start(rx, k, &st), b = uregex_end(rx, k, &st); r.groups.push_back({cv(a), a < 0 ? -1 : cv(b)}); }
    chk();
  };
  Res r; const std::string& mode = c.get("mode")->s;
  if (mode == "search") { if (uregex_find(rx, 0, &st)) grab(r, true); chk(); }
  else if (mode == "fullmatch") { if (uregex_matches(rx, 0, &st)) grab(r, true); chk(); }
  else if (mode == "findall") {
    int32_t pos = 0; bool first = true;
    while (pos <= (int32_t)s.size()) {
      UBool ok = uregex_find(rx, pos, &st); chk(); if (!ok) break;
      grab(r, first); first = false;
      int32_t a = uregex_start(rx, 0, &st), b = uregex_end(rx, 0, &st);
      if (a == b) { if (b >= (int32_t)s.size()) break; pos = b + ((s[b] >= 0xD800 && s[b] < 0xDC00 && b + 1 < (int32_t)s.size()) ? 2 : 1); }
      else pos = b;
    }
  } else throw Err{"unsupported mode " + mode};
  return r;
}

// ---------------------------------------------------------------- RE2
static Res do_re2(const J& c) {
  RE2::Options o; o.set_log_errors(false); o.set_encoding(RE2::Options::EncodingUTF8);
  std::string pre;
  for (auto& f : flags_of(c)) {
    if (f == "i") o.set_case_sensitive(false); else if (f == "s") o.set_dot_nl(true);
    else if (f == "m") pre = "(?m)"; else if (f == "u") {}
    else throw Err{"unsupported flag " + f};
  }
  const std::string& s = c.get("s")->s;
  RE2 rx(pre + c.get("re")->s, o);
  if (!rx.ok()) throw Err{"compile:" + rx.error()};
  int ng = rx.NumberOfCapturingGroups();
  std::vector<absl::string_view> sub(ng + 1);
  return run_utf8(s, c.get("mode")->s, [&](size_t pos, bool whole, std::vector<std::pair<long, long>>& sp) {
    if (!rx.Match(s, pos, s.size(), whole ? RE2::ANCHOR_BOTH : RE2::UNANCHORED, sub.data(), ng + 1)) return false;
    sp.assign(ng + 1, {-1, -1});
    for (int g = 0; g <= ng; g++) if (sub[g].data()) { long a = sub[g].data() - s.data(); sp[g] = {a, a + (long)sub[g].size()}; }
    return true;
  });
}

// ---------------------------------------------------------------- main
static std::string info(const std::string& eng) {
  char b[512];
  if (eng == "pcre2-utf" || eng == "pcre2-ucp") {
    char v[64], u[64]; pcre2_config(PCRE2_CONFIG_VERSION, v); pcre2_config(PCRE2_CONFIG_UNICODE_VERSION, u);
    uint32_t jit = 0; pcre2_config(PCRE2_CONFIG_JIT, &jit);
    snprintf(b, sizeof b, "{\"impl\":\"PCRE2 %s (8-bit, JIT %s, %s) Unicode %s\",\"flags\":[\"i\",\"m\",\"s\",\"x\",\"u\",\"ucp\",\"turkic\",\"caseless_restrict\",\"ext_class\",\"nl_any\"]}",
             v, jit ? "on" : "off", eng == "pcre2-ucp" ? "u=UTF+UCP" : "u=UTF only", u);
  } else if (eng == "onig") {
    snprintf(b, sizeof b, "{\"impl\":\"Oniguruma %s (ONIG_SYNTAX_RUBY, UTF-8) Unicode %s\",\"flags\":[\"i\",\"m\",\"s\",\"x\",\"u\"]}",
             onig_version(), ONIG_UNICODE_VERSION);
  } else if (eng == "icu") {
    UVersionInfo iv, uv; char a[U_MAX_VERSION_STRING_LENGTH], d[U_MAX_VERSION_STRING_LENGTH];
    u_getVersion(iv); u_getUnicodeVersion(uv); u_versionToString(iv, a); u_versionToString(uv, d);
    snprintf(b, sizeof b, "{\"impl\":\"ICU4C uregex %s Unicode %s\",\"flags\":[\"i\",\"m\",\"s\",\"x\",\"u\",\"unixlines\",\"uword\"]}", a, d);
  } else if (eng == "re2") {
    snprintf(b, sizeof b, "{\"impl\":\"RE2 %s (C++ API, UTF-8) Unicode %s\",\"flags\":[\"i\",\"m\",\"s\",\"u\"]}", RE2_PINNED_VERSION, RE2_UNICODE_VERSION);
  } else return "";
  return b;
}

int main(int argc, char** argv) {
  std::ios::sync_with_stdio(false);
  if (argc < 2 || info(argv[1]).empty()) { fprintf(stderr, "usage: %s pcre2-utf|pcre2-ucp|onig|icu|re2\n", argv[0]); return 2; }
  std::string eng = argv[1];
  if (eng == "onig") { OnigEncoding enc[1] = {ONIG_ENCODING_UTF8}; onig_initialize(enc, 1); }
  std::string line;
  while (std::getline(std::cin, line)) {
    if (line.find_first_not_of(" \t\r") == std::string::npos) continue;
    std::string out;
    try {
      P p(line); J req = p.val(); const J* op = req.get("op");
      if (!op) throw std::runtime_error("missing op");
      if (op->s == "info") out = info(eng);
      else if (op->s == "match") {
        out = "{\"r\":[";
        const J* cs = req.get("cases"); size_t n = cs ? cs->a.size() : 0;
        for (size_t k = 0; k < n; k++) {
          if (k) out += ",";
          const J& c = cs->a[k];
          try {
            if (!c.get("re") || !c.get("s") || !c.get("mode")) throw Err{"runtime:malformed case"};
            Res r;
            if (eng == "pcre2-utf") r = do_pcre2(c, false); else if (eng == "pcre2-ucp") r = do_pcre2(c, true);
            else if (eng == "onig") r = do_onig(c); else if (eng == "icu") r = do_icu(c); else r = do_re2(c);
            out += emit(r);
          } catch (const Err& e) { out += jstr("err:" + e.msg); }
          catch (const std::exception& e) { out += jstr(std::string("err:runtime:exception ") + e.what()); }
        }
        out += "]}";
      } else out = "{\"error\":" + jstr("unknown op " + op->s) + "}";
    } catch (const std::exception& e) { out = "{\"error\":" + jstr(std::string("bad request: ") + e.what()) + "}"; }
    fputs(out.c_str(), stdout); fputc('\n', stdout); fflush(stdout);
  }
  return 0;
}
