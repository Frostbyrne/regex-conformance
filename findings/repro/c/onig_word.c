/* Oniguruma 6.9.10 (ONIG_SYNTAX_RUBY, UTF-8): \w vs the documented definition
 * "Unicode: General_Category -- (Letter|Mark|Number|Connector_Punctuation)" (doc/RE),
 * checked against Oniguruma's own \p{L}|\p{M}|\p{N}|\p{Pc}.
 * build: cc onig_word.c -I<prefix>/include <prefix>/lib/libonig.a -o onig_word */
#include <stdio.h>
#include <string.h>
#include <oniguruma.h>

static regex_t *comp(const char *p) {
    regex_t *re; OnigErrorInfo ei;
    OnigEncoding enc = ONIG_ENCODING_UTF8;
    if (onig_new(&re, (const UChar *)p, (const UChar *)p + strlen(p), ONIG_OPTION_NONE, enc, ONIG_SYNTAX_RUBY, &ei) != ONIG_NORMAL) return NULL;
    return re;
}
static int enc8(unsigned c, unsigned char *b) {
    if (c < 0x80) { b[0] = c; return 1; }
    if (c < 0x800) { b[0] = 0xC0 | c >> 6; b[1] = 0x80 | (c & 63); return 2; }
    if (c < 0x10000) { b[0] = 0xE0 | c >> 12; b[1] = 0x80 | (c >> 6 & 63); b[2] = 0x80 | (c & 63); return 3; }
    b[0] = 0xF0 | c >> 18; b[1] = 0x80 | (c >> 12 & 63); b[2] = 0x80 | (c >> 6 & 63); b[3] = 0x80 | (c & 63); return 4;
}
static int full(regex_t *re, unsigned c) {
    unsigned char b[4]; int n = enc8(c, b);
    return onig_match(re, b, b + n, b, NULL, ONIG_OPTION_NONE) == n;
}
int main(void) {
    onig_initialize((OnigEncoding[]){ONIG_ENCODING_UTF8}, 1);
    printf("Oniguruma %s\n", onig_version());
    regex_t *w = comp("\\w"), *doc = comp("[\\p{L}\\p{M}\\p{N}\\p{Pc}]");
    int miss = 0, extra = 0;
    for (unsigned c = 1; c <= 0x10FFFF; c++) {
        if (c >= 0xD800 && c <= 0xDFFF) continue;
        int a = full(w, c), d = full(doc, c);
        if (a != d) {
            if (d) miss++; else extra++;
            if (miss + extra <= 12) printf("U+%04X: \\w=%d  [\\p{L}\\p{M}\\p{N}\\p{Pc}]=%d\n", c, a, d);
        }
    }
    printf("\\w lacks %d code points of L|M|N|Pc and adds %d others\n", miss, extra);
    return 0;
}
