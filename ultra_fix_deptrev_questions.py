#!/usr/bin/env python3
"""
ChurnSense V4.5 — FIX dept_review wizard (empty dimensions / dead buttons)
The dept_review.html template IS a proper wizard, but it renders
dim.mgr_questions — which the route never provides. So every dimension
shows 0/0 with no questions and the Next buttons do nothing.

Fix: give each dimension a set of observer (HoD) questions, mirroring the
staff self-assessment but phrased from the manager's perspective. Now the
wizard has content, the steppers work, and the score computes.

SAFE: only enriches the dimensions list in dept_review_page. .bak created.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  FIX dept_review wizard questions - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_deptrevq_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# 1) Add an OBSERVER_QUESTIONS map right before DIMENSION_MAP
if "OBSERVER_QUESTIONS = {" not in c:
    OBS = '''OBSERVER_QUESTIONS = {
    'purpose': [
        "This employee understands how their work creates real impact.",
        "They connect their daily tasks to the team's bigger goals.",
    ],
    'clarity': [
        "This employee is clear about what is expected of them.",
        "They know how their performance is measured.",
    ],
    'growth': [
        "This employee actively seeks opportunities to learn and grow.",
        "They have shown measurable skill development recently.",
        "I see a clear growth path for this employee here.",
    ],
    'empowerment': [
        "This employee is trusted to make decisions in their role.",
        "They take ownership without needing constant direction.",
        "They have the autonomy needed to do their job well.",
    ],
    'connection': [
        "This employee collaborates well with the team.",
        "They feel like a valued part of the department.",
        "They build positive working relationships.",
        "They communicate openly with colleagues.",
    ],
    'wellbeing': [
        "This employee maintains a healthy, sustainable workload.",
        "They show consistent energy and engagement.",
        "They manage stress and pressure effectively.",
        "Their wellbeing appears stable and supported.",
    ],
    'recognition': [
        "This employee receives fair recognition for good work.",
        "Their contributions are visible and acknowledged.",
    ],
}


'''
    c = c.replace("DIMENSION_MAP = [", OBS + "DIMENSION_MAP = [", 1)
    print("  ✅ OBSERVER_QUESTIONS map added")
else:
    print("  ℹ️  OBSERVER_QUESTIONS already present")

# 2) Enrich the dimensions list with mgr_questions
OLD = '''    dimensions = []
    for d in DIMENSION_MAP:
        dimensions.append({
            'key': d['key'],
            'label': d['label'],
            'icon': d['icon'],
            'staff_score': float(assessment.get(d['staff_col']) or 3),
            'staff_questions': [],  # Could be populated from individual Q answers
        })'''
NEW = '''    dimensions = []
    for d in DIMENSION_MAP:
        dimensions.append({
            'key': d['key'],
            'label': d['label'],
            'icon': d['icon'],
            'staff_score': float(assessment.get(d['staff_col']) or 3),
            'staff_questions': [],
            'mgr_questions': OBSERVER_QUESTIONS.get(d['key'], []),
        })'''
if OLD in c:
    c = c.replace(OLD, NEW)
    print("  ✅ dimensions now include mgr_questions (wizard gets content)")
else:
    print("  ⚠️  dimensions builder not matched")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_deptrevq_{TS}", APP)
    raise SystemExit("Aborted — restored")

# VERIFY
print("\n  VERIFICATION")
with open(APP,'r') as f: v = f.read()
_mgr_ok = "'mgr_questions': OBSERVER_QUESTIONS.get" in v
print(f"  {'✅' if 'OBSERVER_QUESTIONS = {' in v else '❌'} observer questions defined")
print(f"  {'✅' if _mgr_ok else '❌'} dimensions enriched")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 FIXED — Flask auto-reloads. Refresh /dept-review/16:
  • Each dimension now shows real observer questions (not 0/0)
  • 1–5 rating buttons appear per question
  • Next buttons advance through the wizard
  • Submitting computes the HoD's evaluation

  This is the SAME wizard engine as the staff self-assessment — it was
  just starving for question data. Now it's fed.

  After the HoD submits the review → status moves forward → you can
  Run Prediction (the ML + triage step).
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
