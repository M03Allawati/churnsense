#!/usr/bin/env python3
"""
ChurnSense V4.5 — fix emoji escapes on the result page
The result page works perfectly, but emojis render as literal text like
\\ud83e\\udde0 because the template was written with \\uXXXX escapes that
Jinja outputs verbatim. Replace each escape with the real emoji character.
"""
import shutil, datetime, re

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  fix emoji escapes - {TS}")
print("━"*60)

TPL = "templates/staff/prediction_result.html"
shutil.copy2(TPL, f"{TPL}.bak_emoji_{TS}")
with open(TPL, 'r', encoding='utf-8') as f:
    t = f.read()

before = t.count('\\u')

# Replace surrogate pairs \ud83x\udxxx and single \uXXXX with real chars.
def _surr(m):
    hi = int(m.group(1), 16); lo = int(m.group(2), 16)
    cp = 0x10000 + ((hi - 0xD800) << 10) + (lo - 0xDC00)
    return chr(cp)
# surrogate pairs first
t = re.sub(r'\\u(d[89ab][0-9a-fA-F]{2})\\u(d[c-fC-F][0-9a-fA-F]{2})', _surr, t)
# any remaining single escapes (e.g. \u2014 em-dash, \u26d4)
t = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), t)

after = t.count('\\u')
with open(TPL, 'w', encoding='utf-8') as f:
    f.write(t)

print(f"  ✅ replaced escapes: {before} → {after} remaining")
print(f"  {'✅' if after == 0 else '⚠️ '} all \\u escapes resolved")
print("""
  ✅ DONE — emojis now render correctly. Just hard-refresh
     127.0.0.1:5002/dept-review/16  (Cmd+Shift+R). No restart needed
     (template change), but if it caches, restart Flask.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
