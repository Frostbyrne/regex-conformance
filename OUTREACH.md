# Outreach

| # | Target | Item | Status / policy |
|---|---|---|---|
| 1 | https://github.com/fancy-regex/fancy-regex/issues/350 | (?i) backreference fails for case variants with different UTF-8 lengths | **filed 2026-12-07** (disclosed) |
| 2 | bugreport.java.com / JBS | CASE_INSENSITIVE + UNICODE_CASE ranges miss Kelvin/Ohm/ϴ | **OpenJDK bans LLM-generated content in contributions, including JBS issues; a human must report this in their own words.** Evidence: findings/java.md |
| 3 | ICU Jira (unicode-org.atlassian.net) | `\s` documented as `[\t\n\f\r\p{Z}]` but implemented as White_Space | needs a Jira account; ready-to-paste text in findings/icu.md |
| 4 | Oniguruma | `\w` documentation | repository archived on 2025-04-24; no venue |

## Log
| Date | Item | Status |
|---|---|---|
| 2026-12-07 | fancy-regex | filed #350 |
| 2026-12-07 | Java, ICU | human-only / Jira account needed: packages in findings/java.md, findings/icu.md |

| 2026-12-07 | fancy-regex#350 FIXED by maintainer PR #351 (merged) | case-insensitive backref with differing UTF-8 lengths | fixed |
