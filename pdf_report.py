"""
ChurnSense — PDF Report Generator
File: CHURN copy/web/pdf_report.py
"""

import io
import math
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

PAGE_W, PAGE_H = A4
MARGIN = 20 * mm
INNER_W = PAGE_W - 2 * MARGIN

RISK_COLORS = {
    'LOW'     : ('#16a34a', '#f0fdf4', 'LOW RISK'),
    'MEDIUM'  : ('#ca8a04', '#fefce8', 'MEDIUM RISK'),
    'HIGH'    : ('#ea580c', '#fff7ed', 'HIGH RISK'),
    'CRITICAL': ('#dc2626', '#fef2f2', 'CRITICAL RISK'),
}

def _rc(hex_str):
    return colors.HexColor(hex_str)

def _risk(level):
    r = RISK_COLORS.get(level, ('#64748b', '#f8fafc', level))
    return _rc(r[0]), _rc(r[1]), r[2]

def _health_score(pred):
    try:
        js  = int(pred.get('job_satisfaction')   or 1)
        wl  = int(pred.get('work_life_balance')  or 1)
        pf  = int(pred.get('performance_rating') or 1)
        pb  = float(pred.get('probability')      or 0)
        return max(0, min(100, round(
            (((js-1)/3)*100 + ((wl-1)/3)*100 + ((pf-1)/3)*100 + (100-pb)) / 4
        )))
    except:
        return 0

def _health_label(s):
    return ('Excellent','#22c55e') if s>=80 else ('Good','#3b82f6') if s>=60 else ('Fair','#eab308') if s>=40 else ('At Risk','#ef4444')

def _action_plan(risk):
    return {
        'LOW':      ('Maintain & Engage',             '#16a34a', ['Schedule quarterly check-in meeting','Acknowledge recent achievements publicly','Discuss long-term career development goals','Ensure workload remains balanced']),
        'MEDIUM':   ('Career Development Focus',       '#ca8a04', ['Schedule a 1-on-1 career conversation within 2 weeks','Review salary against market benchmarks','Identify growth opportunities or new responsibilities','Check work-life balance and address concerns']),
        'HIGH':     ('Immediate Retention Action',     '#ea580c', ['Schedule urgent 1-on-1 meeting within this week','Conduct salary and benefits review immediately','Identify root cause of dissatisfaction','Create a personalised development plan','Consider role adjustment or promotion if eligible']),
        'CRITICAL': ('Emergency Intervention Required','#dc2626', ['Meet with employee TODAY — do not delay','Prepare a retention package (salary, benefits, title)','Escalate to senior management immediately','Identify a retention sponsor (direct manager + HR head)','Document all actions and follow up within 48 hours']),
    }.get(risk, ('Maintain & Engage','#16a34a',[]))

# ══════════════════════════════════════════════
#  SHARED COMPONENTS
# ══════════════════════════════════════════════
def _header(c, institution_name, pred_id):
    # Dark top bar
    c.setFillColor(_rc('#0f172a'))
    c.rect(0, PAGE_H - 22*mm, PAGE_W, 22*mm, fill=1, stroke=0)
    # Blue left accent
    c.setFillColor(_rc('#3b82f6'))
    c.rect(0, PAGE_H - 22*mm, 4*mm, 22*mm, fill=1, stroke=0)
    # Logo box
    c.setFillColor(_rc('#3b82f6'))
    c.roundRect(MARGIN, PAGE_H - 17*mm, 14*mm, 9*mm, 2*mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont('Helvetica-Bold', 9)
    c.drawCentredString(MARGIN + 7*mm, PAGE_H - 11.5*mm, 'CS')
    # Title
    c.setFillColor(colors.white)
    c.setFont('Helvetica-Bold', 13)
    c.drawString(MARGIN + 17*mm, PAGE_H - 11*mm, 'ChurnSense')
    c.setFillColor(_rc('#3b82f6'))
    c.setFont('Helvetica', 7)
    c.drawString(MARGIN + 17*mm, PAGE_H - 16*mm, 'ML-Powered HR Analytics')
    # Right info
    c.setFillColor(_rc('#94a3b8'))
    c.setFont('Helvetica', 7)
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 9*mm, institution_name.upper())
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 14*mm, f'Report #{pred_id}  •  {datetime.now().strftime("%d %b %Y")}')

def _footer(c, created_by, page_num, total_pages):
    c.setStrokeColor(_rc('#e2e8f0'))
    c.setLineWidth(0.4)
    c.line(MARGIN, 12*mm, PAGE_W - MARGIN, 12*mm)
    c.setFillColor(_rc('#94a3b8'))
    c.setFont('Helvetica', 6.5)
    c.drawString(MARGIN, 8*mm, f'ChurnSense  •  {datetime.now().strftime("%d %b %Y %H:%M")}  •  {created_by}')
    c.drawRightString(PAGE_W - MARGIN, 8*mm, f'Page {page_num} / {total_pages}')
    c.drawCentredString(PAGE_W/2, 8*mm, 'CONFIDENTIAL')

def _section_title(c, y, title):
    """عنوان قسم بسيط مع خط."""
    c.setFillColor(_rc('#3b82f6'))
    c.rect(MARGIN, y + 1*mm, 3*mm, 5*mm, fill=1, stroke=0)
    c.setFillColor(_rc('#1e293b'))
    c.setFont('Helvetica-Bold', 8)
    c.drawString(MARGIN + 6*mm, y + 2*mm, title.upper())
    c.setStrokeColor(_rc('#e2e8f0'))
    c.setLineWidth(0.4)
    c.line(MARGIN + 6*mm + c.stringWidth(title.upper(),'Helvetica-Bold',8) + 3*mm, y + 4*mm, PAGE_W - MARGIN, y + 4*mm)
    return y - 6*mm

def _cell(c, x, y, w, h, label, value):
    """خلية بيانات بسيطة."""
    c.setFillColor(_rc('#f8fafc'))
    c.setStrokeColor(_rc('#e2e8f0'))
    c.setLineWidth(0.4)
    c.roundRect(x, y - h, w, h, 2*mm, fill=1, stroke=1)
    c.setFillColor(_rc('#94a3b8'))
    c.setFont('Helvetica', 6.5)
    c.drawString(x + 3*mm, y - 4*mm, label.upper())
    c.setFillColor(_rc('#1e293b'))
    c.setFont('Helvetica-Bold', 9)
    c.drawString(x + 3*mm, y - 9.5*mm, str(value))

def _mini_bar(c, x, y, w, h, pct, color):
    """شريط صغير للنسبة."""
    c.setFillColor(_rc('#e2e8f0'))
    c.roundRect(x, y, w, h, 1*mm, fill=1, stroke=0)
    if pct > 0:
        c.setFillColor(_rc(color))
        c.roundRect(x, y, w * min(pct/100, 1), h, 1*mm, fill=1, stroke=0)

# ══════════════════════════════════════════════
#  PAGE 1 — Employee Info + Prediction
# ══════════════════════════════════════════════
def _page1(c, pred, institution_name, created_by_name, pn, tp):
    rl   = pred.get('risk_level', 'LOW')
    prob = float(pred.get('probability', 0))
    cr   = pred.get('churn_result', 'No')
    ink, bg, badge = _risk(rl)

    _header(c, institution_name, pred.get('id', 0))
    _footer(c, created_by_name, pn, tp)

    y = PAGE_H - 28*mm

    # ── RISK BANNER ──
    bh = 20*mm
    c.setFillColor(bg)
    c.setStrokeColor(ink)
    c.setLineWidth(1)
    c.roundRect(MARGIN, y - bh, INNER_W, bh, 3*mm, fill=1, stroke=1)
    # left accent bar
    c.setFillColor(ink)
    c.roundRect(MARGIN, y - bh, 4*mm, bh, 2*mm, fill=1, stroke=0)
    c.rect(MARGIN + 2*mm, y - bh, 2*mm, bh, fill=1, stroke=0)
    # Risk label
    c.setFillColor(ink)
    c.setFont('Helvetica-Bold', 14)
    c.drawString(MARGIN + 8*mm, y - 8*mm, badge)
    # Result pill
    ri = _rc('#dc2626') if cr == 'Yes' else _rc('#16a34a')
    rb = _rc('#fef2f2') if cr == 'Yes' else _rc('#f0fdf4')
    rt = 'LIKELY TO CHURN' if cr == 'Yes' else 'LIKELY TO STAY'
    c.setFillColor(rb)
    c.roundRect(MARGIN + 8*mm, y - 16*mm, 38*mm, 6*mm, 2*mm, fill=1, stroke=0)
    c.setFillColor(ri)
    c.setFont('Helvetica-Bold', 7)
    c.drawString(MARGIN + 10*mm, y - 13*mm, rt)
    # Probability
    c.setFillColor(ink)
    c.setFont('Helvetica-Bold', 26)
    c.drawRightString(PAGE_W - MARGIN - 5*mm, y - 12*mm, f'{prob:.1f}%')
    c.setFillColor(_rc('#94a3b8'))
    c.setFont('Helvetica', 6.5)
    c.drawRightString(PAGE_W - MARGIN - 5*mm, y - 18*mm, 'CHURN PROBABILITY')

    y -= bh + 8*mm

    # ── EMPLOYEE INFORMATION ──
    y = _section_title(c, y, 'Employee Information')
    y -= 2*mm

    salary = pred.get('salary')
    sal_str = f"OMR {float(salary):,.0f}" if salary else '—'
    cw = (INNER_W - 3*mm) / 3   # 3 columns
    ch = 12*mm

    row1 = [
        ('Employee Name', pred.get('employee_name') or '—'),
        ('Department',    pred.get('department') or '—'),
        ('Age',           f"{pred.get('age','—')} yrs"),
    ]
    for i, (lbl, val) in enumerate(row1):
        _cell(c, MARGIN + i*(cw+1.5*mm), y, cw, ch, lbl, val)
    y -= ch + 2*mm

    row2 = [
        ('Salary',       sal_str),
        ('Years at Org', f"{pred.get('years','—')} yrs"),
        ('Overtime',     pred.get('overtime') or '—'),
    ]
    for i, (lbl, val) in enumerate(row2):
        _cell(c, MARGIN + i*(cw+1.5*mm), y, cw, ch, lbl, val)
    y -= ch + 8*mm

    # ── ML INPUT FACTORS ──
    y = _section_title(c, y, 'ML Input Factors')
    y -= 2*mm

    cw2 = (INNER_W - 2*mm) / 3
    row3 = [
        ('Work-Life Balance',  f"{pred.get('work_life_balance','—')} / 4"),
        ('Job Satisfaction',   f"{pred.get('job_satisfaction','—')} / 4"),
        ('Performance Rating', f"{pred.get('performance_rating','—')} / 4"),
    ]
    for i, (lbl, val) in enumerate(row3):
        _cell(c, MARGIN + i*(cw2+1*mm), y, cw2, ch, lbl, val)
    y -= ch + 2*mm

    row4 = [
        ('Monthly Overtime',   f"{pred.get('monthly_overtime','—')} hrs"),
        ('Distance from Home', f"{pred.get('distance_from_home','—')} km"),
        ('Last Promotion',     f"{pred.get('last_promotion_years','—')} yrs ago"),
    ]
    for i, (lbl, val) in enumerate(row4):
        _cell(c, MARGIN + i*(cw2+1*mm), y, cw2, ch, lbl, val)
    y -= ch + 8*mm

    # ── HR RECOMMENDATION ──
    y = _section_title(c, y, 'HR Recommendation')
    y -= 2*mm
    advice = pred.get('advice') or 'No recommendation available.'
    rh = 14*mm
    c.setFillColor(bg)
    c.setStrokeColor(ink)
    c.setLineWidth(0.5)
    c.roundRect(MARGIN, y - rh, INNER_W, rh, 2*mm, fill=1, stroke=1)
    c.setFillColor(ink)
    c.roundRect(MARGIN, y - rh, 3*mm, rh, 2*mm, fill=1, stroke=0)
    c.rect(MARGIN+2*mm, y - rh, 2*mm, rh, fill=1, stroke=0)
    c.setFillColor(_rc('#1e293b'))
    c.setFont('Helvetica', 8.5)
    c.drawString(MARGIN + 7*mm, y - 8.5*mm, advice[:110])
    y -= rh + 8*mm

    # ── NOTES ──
    notes = pred.get('notes') or ''
    if notes and notes.strip():
        y = _section_title(c, y, 'Notes')
        y -= 2*mm
        nh = 12*mm
        c.setFillColor(_rc('#f8fafc'))
        c.setStrokeColor(_rc('#e2e8f0'))
        c.setLineWidth(0.4)
        c.roundRect(MARGIN, y - nh, INNER_W, nh, 2*mm, fill=1, stroke=1)
        c.setFillColor(_rc('#1e293b'))
        c.setFont('Helvetica', 8.5)
        c.drawString(MARGIN + 4*mm, y - 7.5*mm, notes[:130])
        y -= nh + 8*mm

    # ── REPORT META ──
    y = _section_title(c, y, 'Report Details')
    y -= 2*mm
    created_at = pred.get('created_at')
    date_str   = created_at.strftime('%d %B %Y') if created_at else '—'
    cw3 = (INNER_W - 3*mm) / 4
    meta = [
        ('Prepared By',   created_by_name),
        ('Institution',   institution_name),
        ('Date',          date_str),
        ('Prediction ID', f'#{pred.get("id","—")}'),
    ]
    for i, (lbl, val) in enumerate(meta):
        _cell(c, MARGIN + i*(cw3+1*mm), y, cw3, ch, lbl, val)


# ══════════════════════════════════════════════
#  PAGE 2 — Health Score + Action Plan
# ══════════════════════════════════════════════
def _page2(c, pred, institution_name, created_by_name, pn, tp):
    rl   = pred.get('risk_level', 'LOW')
    prob = float(pred.get('probability', 0))
    ink, bg, badge = _risk(rl)

    _header(c, institution_name, pred.get('id', 0))
    _footer(c, created_by_name, pn, tp)

    y = PAGE_H - 28*mm

    # ══════════════════════════════════════
    #  HEALTH SCORE CARD
    # ══════════════════════════════════════
    score          = _health_score(pred)
    hs_label, hs_hex = _health_label(score)
    hs_color       = _rc(hs_hex)

    y = _section_title(c, y, 'Employee Health Score')
    y -= 2*mm

    card_h = 52*mm
    c.setFillColor(_rc('#f8fafc'))
    c.setStrokeColor(_rc('#e2e8f0'))
    c.setLineWidth(0.5)
    c.roundRect(MARGIN, y - card_h, INNER_W, card_h, 3*mm, fill=1, stroke=1)

    # ── Left: big score number ──
    lx = MARGIN + 8*mm

    c.setFillColor(hs_color)
    c.setFont('Helvetica-Bold', 44)
    c.drawString(lx, y - 24*mm, str(score))

    score_w = c.stringWidth(str(score), 'Helvetica-Bold', 44)
    c.setFillColor(_rc('#94a3b8'))
    c.setFont('Helvetica', 10)
    c.drawString(lx + score_w + 2*mm, y - 16*mm, '/100')

    # Label badge
    badge_w = 24*mm
    c.setFillColor(hs_color)
    c.roundRect(lx, y - 31*mm, badge_w, 6*mm, 2*mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont('Helvetica-Bold', 7.5)
    c.drawCentredString(lx + badge_w/2, y - 27.5*mm, hs_label.upper())

    # Main progress bar
    bar_x = lx
    bar_y = y - 38*mm
    bar_w = 70*mm
    bar_h = 4*mm
    _mini_bar(c, bar_x, bar_y, bar_w, bar_h, score, hs_hex)
    c.setFillColor(_rc('#64748b'))
    c.setFont('Helvetica', 7)
    c.drawString(bar_x + bar_w + 3*mm, bar_y + 1*mm, f'{score}%')

    # Sub-label
    c.setFillColor(_rc('#94a3b8'))
    c.setFont('Helvetica', 7)
    c.drawString(lx, y - 45*mm, 'Overall employee wellbeing & retention score')

    # ── Right: Gauge ──
    gx = PAGE_W - MARGIN - 26*mm
    gy = y - 26*mm
    gr = 16*mm
    angle = score / 100 * 180

    c.setStrokeColor(_rc('#e2e8f0'))
    c.setLineWidth(7)
    c.arc(gx-gr, gy-gr, gx+gr, gy+gr, 0, 180)
    if angle > 0:
        c.setStrokeColor(hs_color)
        c.setLineWidth(7)
        c.arc(gx-gr, gy-gr, gx+gr, gy+gr, 0, angle)

    rad = math.radians(180 - angle)
    c.setStrokeColor(_rc('#1e293b'))
    c.setLineWidth(1.5)
    c.line(gx, gy, gx + gr*math.cos(rad), gy + gr*math.sin(rad))
    c.setFillColor(_rc('#1e293b'))
    c.circle(gx, gy, 1.8*mm, fill=1, stroke=0)

    c.setFillColor(_rc('#94a3b8'))
    c.setFont('Helvetica', 6)
    c.drawString(gx - gr, gy - 2*mm, '0')
    c.drawRightString(gx + gr, gy - 2*mm, '100')

    y -= card_h + 10*mm

    # ══════════════════════════════════════
    #  BREAKDOWN — 4 sub-scores
    # ══════════════════════════════════════
    y = _section_title(c, y, 'Score Breakdown')
    y -= 3*mm

    try:
        js  = int(pred.get('job_satisfaction')   or 1)
        wl  = int(pred.get('work_life_balance')  or 1)
        pf  = int(pred.get('performance_rating') or 1)
        pb  = float(pred.get('probability')      or 0)
        sub = [
            ('Job Satisfaction',  round(((js-1)/3)*100)),
            ('Work-Life Balance', round(((wl-1)/3)*100)),
            ('Performance',       round(((pf-1)/3)*100)),
            ('Stability',         round(100 - pb)),
        ]
    except:
        sub = [('Job Satisfaction',0),('Work-Life Balance',0),('Performance',0),('Stability',0)]

    sw   = (INNER_W - 6*mm) / 4
    sx   = MARGIN
    sh   = 18*mm

    for name, pct in sub:
        # card
        c.setFillColor(_rc('#ffffff'))
        c.setStrokeColor(_rc('#e2e8f0'))
        c.setLineWidth(0.4)
        c.roundRect(sx, y - sh, sw - 1*mm, sh, 2*mm, fill=1, stroke=1)
        # top color bar
        c.setFillColor(hs_color)
        c.roundRect(sx, y - 2*mm, sw - 1*mm, 2*mm, 1*mm, fill=1, stroke=0)
        # name
        c.setFillColor(_rc('#64748b'))
        c.setFont('Helvetica', 6.5)
        c.drawString(sx + 2*mm, y - 6*mm, name)
        # pct big
        c.setFillColor(hs_color)
        c.setFont('Helvetica-Bold', 13)
        c.drawString(sx + 2*mm, y - 12*mm, f'{pct}%')
        # mini bar
        _mini_bar(c, sx + 2*mm, y - 16*mm, sw - 7*mm, 2*mm, pct, hs_hex)

        sx += sw + 1.5*mm

    y -= sh + 10*mm

    # ══════════════════════════════════════
    #  ACTION PLAN
    # ══════════════════════════════════════
    ap_title, ap_hex, steps = _action_plan(rl)
    ap_ink = _rc(ap_hex)

    y = _section_title(c, y, 'Recommended Action Plan')
    y -= 3*mm

    ap_h = 14*mm + len(steps) * 8*mm
    c.setFillColor(_rc('#f8fafc'))
    c.setStrokeColor(_rc('#e2e8f0'))
    c.setLineWidth(0.5)
    c.roundRect(MARGIN, y - ap_h, INNER_W, ap_h, 3*mm, fill=1, stroke=1)

    # left bar
    c.setFillColor(ap_ink)
    c.roundRect(MARGIN, y - ap_h, 3.5*mm, ap_h, 2*mm, fill=1, stroke=0)
    c.rect(MARGIN+2*mm, y - ap_h, 2*mm, ap_h, fill=1, stroke=0)

    # title
    c.setFillColor(_rc('#94a3b8'))
    c.setFont('Helvetica', 6.5)
    c.drawString(MARGIN + 8*mm, y - 5*mm, 'ACTION PLAN')
    c.setFillColor(ap_ink)
    c.setFont('Helvetica-Bold', 10)
    c.drawString(MARGIN + 8*mm, y - 12*mm, ap_title)

    # steps
    sy = y - 12*mm - 9*mm
    for i, step in enumerate(steps):
        # circle number
        c.setFillColor(ap_ink)
        c.circle(MARGIN + 12*mm, sy + 2*mm, 2.8*mm, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont('Helvetica-Bold', 7)
        c.drawCentredString(MARGIN + 12*mm, sy + 0.8*mm, str(i+1))
        # step text
        c.setFillColor(_rc('#1e293b'))
        c.setFont('Helvetica', 8.5)
        c.drawString(MARGIN + 17*mm, sy + 0.8*mm, step)
        sy -= 8*mm


# ══════════════════════════════════════════════
#  BULK COVER PAGE
# ══════════════════════════════════════════════
def _cover_page(c, institution_name, created_by_name, total, filters_label):
    c.setFillColor(_rc('#0f172a'))
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    c.setFillColor(_rc('#3b82f6'))
    c.rect(0, 0, 6*mm, PAGE_H, fill=1, stroke=0)
    c.rect(0, PAGE_H - 6*mm, PAGE_W, 6*mm, fill=1, stroke=0)

    # Logo
    c.setFillColor(_rc('#3b82f6'))
    c.roundRect(MARGIN, PAGE_H*0.72, 20*mm, 11*mm, 2*mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont('Helvetica-Bold', 12)
    c.drawCentredString(MARGIN + 10*mm, PAGE_H*0.72 + 3.5*mm, 'CS')

    # App name
    c.setFillColor(colors.white)
    c.setFont('Helvetica-Bold', 20)
    c.drawString(MARGIN + 24*mm, PAGE_H*0.72 + 5*mm, 'ChurnSense')
    c.setFillColor(_rc('#3b82f6'))
    c.setFont('Helvetica', 9)
    c.drawString(MARGIN + 24*mm, PAGE_H*0.72, 'ML-Powered HR Analytics Platform')

    # Divider
    c.setStrokeColor(_rc('#1e3a5f'))
    c.setLineWidth(0.8)
    c.line(MARGIN, PAGE_H*0.68, PAGE_W - MARGIN, PAGE_H*0.68)

    # Report title
    c.setFillColor(colors.white)
    c.setFont('Helvetica-Bold', 26)
    c.drawString(MARGIN, PAGE_H*0.55, 'Bulk Churn')
    c.drawString(MARGIN, PAGE_H*0.55 - 11*mm, 'Prediction Report')
    c.setFillColor(_rc('#3b82f6'))
    c.rect(MARGIN, PAGE_H*0.55 - 14*mm, 16*mm, 2*mm, fill=1, stroke=0)

    # Info rows
    iy = PAGE_H*0.55 - 28*mm
    for lbl, val in [
        ('Institution',    institution_name),
        ('Prepared By',    created_by_name),
        ('Total Records',  str(total)),
        ('Date Generated', datetime.now().strftime('%d %B %Y')),
        ('Filter',         filters_label),
    ]:
        c.setFillColor(_rc('#64748b'))
        c.setFont('Helvetica', 7.5)
        c.drawString(MARGIN, iy, lbl.upper())
        c.setFillColor(colors.white)
        c.setFont('Helvetica-Bold', 9)
        c.drawString(MARGIN + 42*mm, iy, val)
        c.setStrokeColor(_rc('#1e3a5f'))
        c.setLineWidth(0.3)
        c.line(MARGIN, iy - 2*mm, PAGE_W - MARGIN, iy - 2*mm)
        iy -= 9*mm

    # Footer bar
    c.setFillColor(_rc('#1e3a5f'))
    c.rect(MARGIN, 15*mm, PAGE_W - 2*MARGIN, 8*mm, fill=1, stroke=0)
    c.setFillColor(_rc('#3b82f6'))
    c.setFont('Helvetica-Bold', 7)
    c.drawCentredString(PAGE_W/2, 18*mm, 'CONFIDENTIAL — FOR AUTHORISED HR PERSONNEL ONLY')


# ══════════════════════════════════════════════
#  PUBLIC API
# ══════════════════════════════════════════════
def generate_prediction_pdf(pred, institution_name, created_by_name):
    buf = io.BytesIO()
    c   = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f'ChurnSense — {pred.get("employee_name","Employee")}')
    c.setAuthor('ChurnSense Platform')
    _page1(c, pred, institution_name, created_by_name, 1, 2)
    c.showPage()
    _page2(c, pred, institution_name, created_by_name, 2, 2)
    c.save()
    buf.seek(0)
    return buf.read()


def generate_bulk_pdf(preds, institution_name, created_by_name, filters_label='All Predictions'):
    buf         = io.BytesIO()
    c           = canvas.Canvas(buf, pagesize=A4)
    total       = len(preds)
    total_pages = total * 2 + 1
    _cover_page(c, institution_name, created_by_name, total, filters_label)
    c.showPage()
    for i, pred in enumerate(preds):
        _page1(c, pred, institution_name, created_by_name, i*2+2, total_pages)
        c.showPage()
        _page2(c, pred, institution_name, created_by_name, i*2+3, total_pages)
        c.showPage()
    c.save()
    buf.seek(0)
    return buf.read()


# ─── V40 MODE-AWARE: Smart Fusion PDF Report ─────────────────────────────
def generate_smart_fusion_pdf(pred, institution_name, created_by_name,
                                assessment=None, hod_review=None, hod_parallel=None,
                                staff_perf=None, discrepancy=None):
    """
    Generate a comprehensive Smart Fusion (V3.5) PDF report.
    Different from generate_prediction_pdf: includes triangulation analysis,
    20Q breakdown, 3 perspectives, adjustment math.
    """
    import io
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm, mm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    )
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    
    # Custom styles
    h1 = ParagraphStyle('H1', parent=styles['Title'], fontSize=22, textColor=colors.HexColor('#6366f1'),
                       spaceAfter=12, alignment=TA_CENTER, fontName='Helvetica-Bold')
    h2 = ParagraphStyle('H2', parent=styles['Heading2'], fontSize=14, textColor=colors.HexColor('#1f2937'),
                       spaceAfter=10, spaceBefore=14, fontName='Helvetica-Bold')
    body = ParagraphStyle('Body', parent=styles['Normal'], fontSize=10, leading=14, textColor=colors.HexColor('#374151'))
    small = ParagraphStyle('Small', parent=styles['Normal'], fontSize=8, leading=10, textColor=colors.HexColor('#6b7280'))
    center = ParagraphStyle('Center', parent=styles['Normal'], fontSize=10, alignment=TA_CENTER)
    badge = ParagraphStyle('Badge', parent=styles['Normal'], fontSize=9, textColor=colors.white,
                          backColor=colors.HexColor('#8b5cf6'), alignment=TA_CENTER,
                          borderPadding=4, fontName='Helvetica-Bold')
    
    elements = []
    
    # ─── COVER PAGE ───────────────────────────────────────────
    elements.append(Spacer(1, 1*cm))
    elements.append(Paragraph("🧠 V3.5 SMART FUSION", h1))
    elements.append(Paragraph("Triangulated Churn Prediction Report", h2))
    elements.append(Spacer(1, 0.6*cm))
    
    # Method badge
    method_badge = Table([['🧠 SMART FUSION V3.5  ·  TRIANGULATED ML PREDICTION']], colWidths=[16*cm])
    method_badge.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#8b5cf6')),
        ('TEXTCOLOR', (0,0), (-1,-1), colors.white),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(method_badge)
    elements.append(Spacer(1, 0.7*cm))
    
    # Employee summary
    summary = [
        ['Employee:', pred.get('employee_name', '—')],
        ['Department:', pred.get('department', '—')],
        ['Institution:', institution_name],
        ['Generated by:', created_by_name],
        ['Date:', pred.get('created_at').strftime('%d %B %Y, %H:%M') if pred.get('created_at') else '—'],
    ]
    t = Table(summary, colWidths=[5*cm, 11*cm])
    t.setStyle(TableStyle([
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('TEXTCOLOR', (0,0), (0,-1), colors.HexColor('#6b7280')),
        ('TEXTCOLOR', (1,0), (1,-1), colors.HexColor('#111827')),
        ('FONTNAME', (1,0), (1,-1), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 0.8*cm))
    
    # ─── SECTION 1: EXECUTIVE SUMMARY ──────────────────────────
    elements.append(Paragraph("📊 Executive Summary", h2))
    
    risk = (pred.get('risk_level') or 'MEDIUM').upper()
    risk_color = {'HIGH': '#ef4444', 'CRITICAL': '#dc2626', 'MEDIUM': '#f59e0b', 'LOW': '#10b981'}.get(risk, '#6b7280')
    prob = pred.get('probability', 0)
    adj_prob = pred.get('adjusted_probability') or (prob/100.0 if prob else 0)
    
    big_result = [
        ['CHURN PROBABILITY (Triangulated)', 'RISK LEVEL'],
        [f'{(adj_prob*100):.1f}%' if adj_prob else f'{prob}%', risk]
    ]
    bt = Table(big_result, colWidths=[8*cm, 8*cm])
    bt.setStyle(TableStyle([
        ('FONTSIZE', (0,0), (-1,0), 9),
        ('FONTSIZE', (0,1), (-1,1), 26),
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica-Bold'),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#6b7280')),
        ('TEXTCOLOR', (0,1), (0,1), colors.HexColor('#6366f1')),
        ('TEXTCOLOR', (1,1), (1,1), colors.HexColor(risk_color)),
        ('TOPPADDING', (0,0), (-1,-1), 14),
        ('BOTTOMPADDING', (0,0), (-1,-1), 14),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f9fafb')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#e5e7eb')),
        ('LINEAFTER', (0,0), (0,-1), 1, colors.HexColor('#e5e7eb')),
    ]))
    elements.append(bt)
    elements.append(Spacer(1, 0.5*cm))
    
    # Alignment info
    if discrepancy:
        align_data = [
            ['Alignment Level:', (discrepancy.get('alignment_level') or 'aligned').replace('_', ' ').title()],
            ['Discrepancy Score:', f"{discrepancy.get('discrepancy_score', 0):.3f}"],
            ['Adjustment Factor:', f"{discrepancy.get('prediction_adjustment_factor', 1):.2f}x"],
            ['Evidence Strength:', (discrepancy.get('evidence_strength') or 'weak').title()],
            ['Trust Factor:', f"{(discrepancy.get('trust_factor', 1) * 100):.0f}%"],
        ]
        at = Table(align_data, colWidths=[5*cm, 11*cm])
        at.setStyle(TableStyle([
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('TEXTCOLOR', (0,0), (0,-1), colors.HexColor('#6b7280')),
            ('FONTNAME', (1,0), (1,-1), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f0fdf4')),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#86efac')),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('TOPPADDING', (0,0), (-1,-1), 4),
        ]))
        elements.append(at)
    
    elements.append(PageBreak())
    
    # ─── SECTION 2: THREE PERSPECTIVES ──────────────────────────
    elements.append(Paragraph("📊 Section 2: Three Perspectives Triangulation", h2))
    elements.append(Paragraph(
        "This V3.5 method triangulates three independent data sources to detect self-report bias "
        "and improve prediction accuracy beyond what single-source ML can achieve.",
        body
    ))
    elements.append(Spacer(1, 0.3*cm))
    
    perspectives = [
        ['', '👤 STAFF SELF-REPORT', '👔 HOD REVIEW', '📁 HR RECORDS']
    ]
    
    sat_val = f"{assessment.get('overall_score', 0):.2f}/5" if assessment and assessment.get('overall_score') else '—'
    hod_skill = f"{hod_review.get('skills_score_observed', 0)}/5" if hod_review and hod_review.get('skills_score_observed') else '—'
    
    perspectives.append(['Primary Score', sat_val, hod_skill, f"Salary: {pred.get('salary', 0)}"])
    
    s_tasks = f"{staff_perf.get('tasks_completed_self', 0)}/{staff_perf.get('tasks_assigned_self', 0)}" if staff_perf else '0/0'
    h_tasks = f"{hod_review.get('tasks_completed_observed', 0)}/{hod_review.get('tasks_assigned_observed', 0)}" if hod_review else '0/0'
    perspectives.append(['Tasks', s_tasks, h_tasks, f"Years: {pred.get('years', '—')}"])
    
    s_certs = f"{staff_perf.get('certifications_count', 0)}" if staff_perf else '0'
    h_certs = f"{hod_review.get('certifications_verified', 0)}" if hod_review else '0'
    perspectives.append(['Certifications', s_certs, h_certs, f"Dept: {pred.get('department', '—')}"])
    
    pt = Table(perspectives, colWidths=[3.5*cm, 4*cm, 4*cm, 4.5*cm])
    pt.setStyle(TableStyle([
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTNAME', (0,1), (0,-1), 'Helvetica-Bold'),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f3f4f6')),
        ('BACKGROUND', (1,0), (1,0), colors.HexColor('#dbeafe')),
        ('BACKGROUND', (2,0), (2,0), colors.HexColor('#dcfce7')),
        ('BACKGROUND', (3,0), (3,0), colors.HexColor('#fef3c7')),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e5e7eb')),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(pt)
    elements.append(Spacer(1, 0.5*cm))
    
    # ─── SECTION 3: 20Q BREAKDOWN ──────────────────────────────
    if assessment and hod_parallel:
        elements.append(Paragraph("📋 Section 3: 20 Questions Triangulation (Staff vs HoD)", h2))
        elements.append(Paragraph(
            "Each question answered by both Staff and HoD independently. Discrepancies (±2 or more) indicate "
            "potential bias and contribute to the ML adjustment factor.",
            body
        ))
        elements.append(Spacer(1, 0.2*cm))
        
        q_map = [
            ('🎯 Purpose', 'Q1: Meaningful impact', 'purpose_q1', 'q01_meaningful_impact_hod'),
            ('', 'Q2: Understands mission', 'purpose_q2', 'q02_org_mission_hod'),
            ('🧭 Clarity', 'Q3: Success criteria', 'clarity_q1', 'q03_role_success_hod'),
            ('', 'Q4: Priorities clear', 'clarity_q2', 'q04_priorities_clear_hod'),
            ('❤️ Wellbeing', 'Q5: Workload manageable', 'wellbeing_q1', 'q05_workload_manageable_hod'),
            ('', 'Q6: Work-life balance', 'wellbeing_q2', 'q06_work_life_balance_hod'),
            ('', 'Q7: Stress managed', 'wellbeing_q3', 'q07_stress_managed_hod'),
            ('🤝 Connection', 'Q8: Team collaboration', 'connection_q1', 'q08_team_collaboration_hod'),
            ('', 'Q9: Belonging', 'connection_q2', 'q09_belonging_hod'),
            ('', 'Q10: Communication', 'connection_q3', 'q10_communication_hod'),
            ('💪 Empowerment', 'Q11: Autonomy', 'empowerment_q1', 'q11_autonomy_hod'),
            ('', 'Q12: Decision input', 'empowerment_q2', 'q12_decisions_input_hod'),
            ('', 'Q13: Resources adequate', 'empowerment_q3', 'q13_resources_adequate_hod'),
            ('🌱 Growth', 'Q14: Learning opps', 'growth_q1', 'q14_learning_opportunities_hod'),
            ('', 'Q15: Career path', 'growth_q2', 'q15_career_development_hod'),
            ('', 'Q16: Skills growing', 'growth_q3', 'q16_skills_growth_hod'),
            ('⭐ Respect', 'Q17: Respected', 'respect_q1', 'q17_respected_at_work_hod'),
            ('', 'Q18: Feedback', 'feedback_q1', 'q18_meaningful_feedback_hod'),
            ('', 'Q19: Recognition', 'connection_q4', 'q19_recognition_hod'),
            ('', 'Q20: Opinions valued', 'wellbeing_q4', 'q20_opinions_valued_hod'),
        ]
        
        q_table_data = [['Dim', 'Question', 'Staff', 'HoD', 'Match']]
        for dim, qtext, scol, hcol in q_map:
            sval = assessment.get(scol)
            hval = hod_parallel.get(hcol) if hod_parallel else None
            sstr = f"{sval}/5" if sval is not None else '—'
            hstr = f"{hval}/5" if hval is not None else '—'
            if sval is not None and hval is not None:
                diff = abs(hval - sval)
                if diff == 0: match = '✓ Match'
                elif diff == 1: match = '±1'
                else: match = f'±{diff}'
            else:
                match = 'N/A'
            q_table_data.append([dim, qtext, sstr, hstr, match])
        
        qt = Table(q_table_data, colWidths=[2.5*cm, 6.5*cm, 2*cm, 2*cm, 2.5*cm])
        qt.setStyle(TableStyle([
            ('FONTSIZE', (0,0), (-1,-1), 7),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#6366f1')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('TEXTCOLOR', (2,1), (2,-1), colors.HexColor('#3b82f6')),
            ('TEXTCOLOR', (3,1), (3,-1), colors.HexColor('#22c55e')),
            ('ALIGN', (2,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.3, colors.HexColor('#e5e7eb')),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f9fafb')]),
        ]))
        elements.append(qt)
        elements.append(PageBreak())
    
    # ─── SECTION 4: ML ADJUSTMENT MATH ─────────────────────────
    elements.append(Paragraph("🧮 Section 4: ML Adjustment Calculation", h2))
    elements.append(Paragraph(
        "The Smart Fusion algorithm adjusts the raw ML output based on the alignment between perspectives. "
        "When perspectives agree (high alignment), the raw prediction is trusted; when they diverge, "
        "the prediction is amplified to reflect the underlying conflict.",
        body
    ))
    elements.append(Spacer(1, 0.3*cm))
    
    raw_prob = pred.get('probability', 0)
    factor = (discrepancy.get('prediction_adjustment_factor') if discrepancy else 1) or 1
    final = adj_prob * 100 if adj_prob else raw_prob
    
    calc = [
        ['Step', 'Value', 'Description'],
        ['1. Raw ML Probability', f'{raw_prob}%', 'RF + NN ensemble output'],
        ['2. Discrepancy Score', f"{discrepancy.get('discrepancy_score', 0):.3f}" if discrepancy else '0.000', 'Calculated from perspective gaps'],
        ['3. Adjustment Factor', f'{factor:.2f}x', '0.5 (aligned) to 2.0x (suspicious)'],
        ['4. Final Probability', f'{final:.1f}%', 'Raw × Factor (capped 0-100)'],
        ['5. Risk Band', risk, 'Final classification'],
    ]
    ct = Table(calc, colWidths=[5*cm, 4*cm, 7*cm])
    ct.setStyle(TableStyle([
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTNAME', (1,1), (1,-1), 'Helvetica-Bold'),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1f2937')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('TEXTCOLOR', (1,1), (1,-1), colors.HexColor('#6366f1')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e5e7eb')),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f3f4f6')]),
    ]))
    elements.append(ct)
    elements.append(Spacer(1, 0.5*cm))
    
    # ─── SECTION 5: HR AUDIT DECISION ──────────────────────────
    if pred.get('audit_decision') and pred.get('audit_decision') != 'pending':
        elements.append(Paragraph("📝 Section 5: HR Audit Decision", h2))
        
        decision = pred.get('audit_decision', 'pending').title()
        d_color = {
            'Approved': '#22c55e',
            'Overridden': '#ef4444',
            'Flagged': '#f59e0b',
            'Escalated': '#a855f7'
        }.get(decision, '#6b7280')
        
        audit = [
            ['Decision:', decision],
            ['Reason:', pred.get('audit_reason') or '—'],
            ['Audited at:', pred.get('audited_at').strftime('%d %B %Y, %H:%M') if pred.get('audited_at') else '—'],
        ]
        at = Table(audit, colWidths=[3.5*cm, 12.5*cm])
        at.setStyle(TableStyle([
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('TEXTCOLOR', (0,0), (0,-1), colors.HexColor('#6b7280')),
            ('TEXTCOLOR', (1,0), (1,0), colors.HexColor(d_color)),
            ('FONTNAME', (1,0), (1,0), 'Helvetica-Bold'),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f9fafb')),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#e5e7eb')),
            ('LEFTPADDING', (0,0), (-1,-1), 10),
        ]))
        elements.append(at)
    
    # ─── FOOTER ────────────────────────────────────────────────
    elements.append(Spacer(1, 1*cm))
    elements.append(Paragraph(
        "This report uses the V3.5 Smart Fusion methodology — combining Staff self-assessment, "
        "HoD parallel review, and HR records via discrepancy-aware ML adjustment. "
        "Generated by ChurnSense for internal HR audit purposes.",
        small
    ))
    
    doc.build(elements)
    return buf.getvalue()
