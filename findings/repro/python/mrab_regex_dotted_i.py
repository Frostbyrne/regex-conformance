"""mrab-regex: default IGNORECASE (documented as simple case folding) treats I/i/U+0130/U+0131 with the Turkic pairs.
KNOWN: maintainer explanation in https://github.com/mrabarnett/mrab-regex/issues/178 (by design).
run: <venv>/bin/python -I mrab_regex_dotted_i.py"""
import regex
print("regex", regex.__version__)
cases = [("i", "İ"), ("I", "ı"), ("[a-z]", "İ"), (r"(.)\1", "Iı")]
for p, s in cases:
    print(f"regex.fullmatch({p!r}, {s!r}, regex.I) ->", bool(regex.fullmatch(p, s, flags=regex.I)),
          "| expected False (CaseFolding.txt has these pairs only as T entries)")
# FULLCASE: U+0130 full-folds (F) to 'i' + U+0307, but regex treats it as Turkic 'i'
print("regex.fullmatch('i\\u0307', '\\u0130', I|F) ->", bool(regex.fullmatch("i̇", "İ", flags=regex.I | regex.F)), "| expected True")
