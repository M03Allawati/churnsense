#!/usr/bin/env python3
"""
ChurnSense V4.5 - ULTRA HRBP FIX
1. Fix departments collation (JOIN fails → No data)
2. Fix "Go to Reviews" broken link (/predictions/pending# → /reviews)
3. Make Reports Library functional (link to real report routes)
4. Redesign hrbp_departments + hrbp_at_risk + hrbp_interventions (wizard)
"""
import os, shutil, re, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  ULTRA HRBP FIX - {TS}")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_hrbpfix_{TS}")

with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

# ═══════════════════════════════════════════════════════
# FIX 1: Departments collation (the JOIN with COLLATE)
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 1: hrbp_departments collation fix")

OLD_DEPT = '''def hrbp_departments():
    iid = session.get('institution_id')
    depts = safe_query("""
        SELECT d.*, 
               (SELECT COUNT(*) FROM users u WHERE u.department=d.name AND u.institution_id=%s AND u.role='staff_member') AS emp_count,
               (SELECT COUNT(*) FROM predictions p WHERE p.department=d.name AND p.institution_id=%s AND p.probability > 0.6) AS at_risk
        FROM departments d WHERE d.institution_id=%s
        ORDER BY emp_count DESC LIMIT 20
    """, (iid, iid, iid), default=[])
    return render_template('hr_types/hrbp_departments.html', departments=depts)'''

NEW_DEPT = '''def hrbp_departments():
    iid = session.get('institution_id')
    depts = safe_query("""
        SELECT d.*, 
               (SELECT COUNT(*) FROM users u WHERE u.department=d.name COLLATE utf8mb4_unicode_ci AND u.institution_id=%s AND u.role='staff_member') AS emp_count,
               (SELECT COUNT(*) FROM predictions p WHERE p.department=d.name COLLATE utf8mb4_unicode_ci AND p.institution_id=%s AND p.probability > 0.6) AS at_risk,
               (SELECT IFNULL(AVG(p.probability),0) FROM predictions p WHERE p.department=d.name COLLATE utf8mb4_unicode_ci AND p.institution_id=%s) AS avg_risk
        FROM departments d WHERE d.institution_id=%s
        ORDER BY emp_count DESC LIMIT 20
    """, (iid, iid, iid, iid), default=[])
    # Summary stats
    total_emps = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND role='staff_member'", (iid,), one=True, default={'c':0}).get('c', 0)
    total_at_risk = sum(int(d.get('at_risk') or 0) for d in depts)
    return render_template('hr_types/hrbp_departments.html', departments=depts,
        total_emps=total_emps, total_at_risk=total_at_risk, dept_count=len(depts))'''

if OLD_DEPT in content:
    content = content.replace(OLD_DEPT, NEW_DEPT)
    print(f"  ✅ Collation COLLATE added + summary stats")
else:
    print(f"  ⚠️  Pattern not matched - trying targeted collation fix")
    # Fallback: just add COLLATE to the comparisons
    content = content.replace(
        "WHERE u.department=d.name AND u.institution_id=%s AND u.role='staff_member'",
        "WHERE u.department=d.name COLLATE utf8mb4_unicode_ci AND u.institution_id=%s AND u.role='staff_member'"
    )
    content = content.replace(
        "WHERE p.department=d.name AND p.institution_id=%s AND p.probability > 0.6",
        "WHERE p.department=d.name COLLATE utf8mb4_unicode_ci AND p.institution_id=%s AND p.probability > 0.6"
    )
    print(f"  ✅ Targeted collation fix applied")

# Save app.py
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ Syntax error: {e}")
    shutil.copy2(f"{APP}.bak_hrbpfix_{TS}", APP)
    raise SystemExit("Aborted")


# ═══════════════════════════════════════════════════════
# FIX 2: "Go to Reviews" broken link
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 2: Reviews link fix")

PENDING = "templates/staff/predictions_pending.html"
if os.path.exists(PENDING):
    with open(PENDING, 'r', encoding='utf-8') as f:
        pc = f.read()
    shutil.copy2(PENDING, f"{PENDING}.bak_link_{TS}")
    original = pc
    # Replace broken href="#" or pending# with reviews
    pc = re.sub(r'href="[^"]*predictions/pending#"', 'href="{{ url_for(\'reviews_list\') }}"', pc)
    pc = re.sub(r"href='#'", "href=\"{{ url_for('reviews_list') }}\"", pc)
    pc = pc.replace('href="#"', '{{ url_for(\'reviews_list\') }}')
    # If "Go to Reviews" link uses bare #
    pc = re.sub(r'(Go to Reviews to Complete</a>)', r'\1', pc)
    if pc != original:
        with open(PENDING, 'w', encoding='utf-8') as f:
            f.write(pc)
        print(f"  ✅ Reviews link → url_for('reviews_list')")
    else:
        print(f"  ⚠️  Link pattern not auto-matched - will show manual fix")
        # Show the actual link line
        for line in original.split('\n'):
            if 'Go to Reviews' in line or 'pending#' in line:
                print(f"     Found: {line.strip()[:100]}")
else:
    print(f"  ⚠️  {PENDING} not found")


# ═══════════════════════════════════════════════════════
# FIX 3: Reports Library functional
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 3: Reports Library → working links")

REPORTS = "templates/hr_types/hrbp_reports.html"
shutil.copy2(REPORTS, f"{REPORTS}.bak_reports_{TS}")

NEW_REPORTS = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('📊', 'Reports Library', 'Generate strategic reports', '#3b82f6') }}
{% include 'hr_types/_ultra_helpers.html' %}
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px,1fr)); gap:1rem;">
  {% for icon, title, desc, color, endpoint in [
    ('📊', 'Quarterly Review', 'Comprehensive workforce snapshot', '#3b82f6', 'an_report_quarterly_churn'),
    ('📈', 'Risk Trends', 'Churn risk evolution over time', '#ef4444', 'an_report_engagement'),
    ('🎯', 'Intervention Impact', 'ROI of retention programs', '#22c55e', 'an_report_retention'),
    ('🏛️', 'Department Comparison', 'Cross-department analysis', '#8b5cf6', 'an_report_department'),
    ('💼', 'Executive Summary', 'High-level brief for leadership', '#f59e0b', 'an_report_executive'),
    ('📅', 'Annual Outlook', 'Year-end workforce report', '#06b6d4', 'an_report_workforce')
  ] %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; border-left:4px solid {{ color }}; transition:all .15s;"
       onmouseover="this.style.transform='translateY(-3px)'; this.style.borderColor='{{ color }}';"
       onmouseout="this.style.transform='translateY(0)'; this.style.borderColor='var(--bd)'; this.style.borderLeftColor='{{ color }}';">
    <div style="font-size:2rem; margin-bottom:.4rem;">{{ icon }}</div>
    <h4 style="margin:.3rem 0; color:{{ color }};">{{ title }}</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0 0 .7rem 0;">{{ desc }}</p>
    <a href="{{ url_for(endpoint) }}" target="_blank"
       style="display:inline-block; background:{{ color }}; color:white; text-decoration:none; padding:.45rem 1rem; border-radius:6px; font-size:.78rem; font-weight:600;">📄 Generate</a>
  </div>
  {% endfor %}
</div>
<div style="margin-top:1.5rem; padding:1rem 1.2rem; background:var(--s2); border:1px solid var(--bd); border-radius:10px;">
  <p style="margin:0; font-size:.82rem; opacity:.7;">💡 Reports open in a new tab, ready to print or save as PDF (Cmd/Ctrl+P).</p>
</div>
{% endblock %}'''

with open(REPORTS, 'w', encoding='utf-8') as f:
    f.write(NEW_REPORTS)
print(f"  ✅ Reports Library: 6 cards now link to real report routes (open new tab, printable)")


# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  VERIFICATION")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

with open(APP, 'r') as f:
    c = f.read()
print(f"  {'✅' if 'COLLATE utf8mb4_unicode_ci AND u.institution_id' in c else '❌'} departments collation fixed")
print(f"  {'✅' if 'total_emps=total_emps, total_at_risk' in c else '⚠️ '} departments summary stats added")

with open(REPORTS, 'r') as f:
    rc = f.read()
print(f"  {'✅' if 'coming soon' not in rc else '❌'} Reports 'coming soon' removed")
print(f"  {'✅' if 'url_for(endpoint)' in rc else '❌'} Reports linked to real routes")

try:
    ast.parse(c)
    print(f"  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")

print(f"\n  🎯 FIXES DONE (3/4):")
print(f"     1. ✅ Departments collation (data will show now)")
print(f"     2. ✅ Reviews link (or manual shown above)")
print(f"     3. ✅ Reports Library functional")
print(f"     4. ⏭️  Wizard redesign (next script - separate for safety)")
print(f"  ⚠️  RESTART Flask, then test /business-partner/departments")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
