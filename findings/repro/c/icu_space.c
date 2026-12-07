/* ICU4C uregex: \s vs the documented set [\t\n\f\r\p{Z}].
 * build: cc icu_space.c $(pkg-config --cflags --libs icu-i18n icu-uc) -o icu_space */
#include <stdio.h>
#include <unicode/uregex.h>
#include <unicode/uchar.h>
#include <unicode/uversion.h>

static int matches(URegularExpression *re, UChar32 c) {
    UChar buf[3]; int32_t n = 0; UErrorCode st = U_ZERO_ERROR;
    U16_APPEND_UNSAFE(buf, n, c); buf[n] = 0;
    uregex_setText(re, buf, n, &st);
    UBool m = uregex_matches(re, 0, &st);
    return U_SUCCESS(st) && m;
}

int main(void) {
    UVersionInfo v; char vs[U_MAX_VERSION_STRING_LENGTH];
    u_getVersion(v); u_versionToString(v, vs); printf("ICU %s\n", vs);
    UErrorCode st = U_ZERO_ERROR; UParseError pe;
    UChar pat[] = {'\\', 's', 0};
    URegularExpression *re = uregex_open(pat, -1, 0, &pe, &st);
    UChar docpat[] = u"[\\t\\n\\f\\r\\p{Z}]";
    URegularExpression *doc = uregex_open(docpat, -1, 0, &pe, &st);
    if (U_FAILURE(st)) { printf("open failed %s\n", u_errorName(st)); return 1; }
    int diffs = 0;
    for (UChar32 c = 1; c <= 0x10FFFF; c++) {
        if (c >= 0xD800 && c <= 0xDFFF) continue;
        int a = matches(re, c), b = matches(doc, c);
        if (a != b) { printf("U+%04X: \\s=%d  documented-set=%d\n", (unsigned)c, a, b); diffs++; }
    }
    printf("%d differences\n", diffs);
    uregex_close(re); uregex_close(doc);
    return 0;
}
