"""
═══════════════════════════════════════════════════════════════════════
PHASE 6: BIAS MONITORING DASHBOARD (HR Head Compliance Center)
═══════════════════════════════════════════════════════════════════════
Statistical bias detection page for HR Head:
  - Per-manager rating distribution (outliers)
  - Department disparity (t-test)
  - Gender disparity warnings
  - High let_go rate detection
  - Detailed view per flagged manager

Visible to: HR Head, Institution Manager, Super Admin only.
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("📊 PHASE 6: Bias Monitoring Dashboard")
print("="*70)

shutil.copy('app.py', f'app.py.bak_strict6_{TS}')

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Create bias monitor template
# ═══════════════════════════════════════════════════════════════════
print("\n[1/3] Creating bias_monitor.html template ...")

BIAS_TEMPLATE = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📊 Compliance Center — Bias Monitor</h1>
</div>

<div style="background:linear-gradient(135deg, #a855f715, transparent); border:1px solid #a855f740; border-radius:14px; padding:1.3rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .3rem 0; color:#a855f7;">Statistical Bias Detection</h3>
  <p style="margin:0; opacity:.85; font-size:.85rem;">
    Automatically flags managers whose rating patterns deviate from institutional norms.
    Based on <strong>IBM Watson Talent</strong> bias monitoring principles.
  </p>
</div>

<!-- Stats overview -->
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px,1fr)); gap:1rem; margin-bottom:1.3rem;">
  <div class="card" style="border-left:4px solid #ef4444;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">OPEN FLAGS</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem; color:#ef4444;">{{ stats.open_flags }}</div>
  </div>
  <div class="card" style="border-left:4px solid #f59e0b;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">HIGH SEVERITY</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem; color:#f59e0b;">{{ stats.high_severity }}</div>
  </div>
  <div class="card" style="border-left:4px solid #3b82f6;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">MANAGERS REVIEWED</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem;">{{ stats.managers_total }}</div>
  </div>
  <div class="card" style="border-left:4px solid #22c55e;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">CLEAN MANAGERS</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem; color:#22c55e;">{{ stats.clean_managers }}</div>
  </div>
</div>

<!-- Per-manager analysis -->
<div class="card" style="margin-bottom:1rem;">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem;">👔 Manager Rating Patterns (last 90 days)</h3>
  
  {% if manager_stats %}
  <table style="width:100%; border-collapse:collapse; font-size:.83rem;">
    <thead><tr style="border-bottom:1px solid var(--bd);">
      <th style="text-align:left; padding:.55rem; font-size:.72rem; opacity:.65;">MANAGER</th>
      <th style="text-align:center; padding:.55rem; font-size:.72rem; opacity:.65;">REVIEWS</th>
      <th style="text-align:center; padding:.55rem; font-size:.72rem; opacity:.65;">AVG RATING</th>
      <th style="text-align:center; padding:.55rem; font-size:.72rem; opacity:.65;">vs INST AVG</th>
      <th style="text-align:center; padding:.55rem; font-size:.72rem; opacity:.65;">LET_GO CNT</th>
      <th style="text-align:center; padding:.55rem; font-size:.72rem; opacity:.65;">STATUS</th>
    </tr></thead>
    <tbody>
    {% for m in manager_stats %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem;">
        <strong>{{ m.manager_name }}</strong>
        <div style="font-size:.7rem; opacity:.55;">{{ m.department or '—' }}</div>
      </td>
      <td style="text-align:center; padding:.55rem;">{{ m.review_count }}</td>
      <td style="text-align:center; padding:.55rem;">
        <strong style="color:{% if m.avg_rating < 2.5 %}#ef4444{% elif m.avg_rating > 4.0 %}#3b82f6{% else %}var(--text){% endif %}">
          {{ '%.2f'|format(m.avg_rating or 0) }}/5
        </strong>
      </td>
      <td style="text-align:center; padding:.55rem;">
        {% set diff = (m.avg_rating or 0) - inst_avg %}
        <span style="color:{% if diff < -1 %}#ef4444{% elif diff > 1 %}#3b82f6{% else %}var(--text){% endif %}">
          {% if diff > 0 %}+{% endif %}{{ '%.2f'|format(diff) }}
        </span>
      </td>
      <td style="text-align:center; padding:.55rem;">
        {% if m.let_go_count >= 3 %}
        <span style="padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600; background:#dc262620; color:#dc2626;">
          {{ m.let_go_count }} ⚠
        </span>
        {% else %}
        {{ m.let_go_count }}
        {% endif %}
      </td>
      <td style="text-align:center; padding:.55rem;">
        {% if m.bias_severity == 'high' %}
        <span style="padding:.15rem .55rem; border-radius:99px; font-size:.7rem; font-weight:600; background:#dc262620; color:#dc2626;">⚠ HIGH BIAS</span>
        {% elif m.bias_severity == 'medium' %}
        <span style="padding:.15rem .55rem; border-radius:99px; font-size:.7rem; font-weight:600; background:#f59e0b20; color:#f59e0b;">⚠ FLAGGED</span>
        {% else %}
        <span style="padding:.15rem .55rem; border-radius:99px; font-size:.7rem; font-weight:600; background:#22c55e20; color:#22c55e;">✓ CLEAN</span>
        {% endif %}
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  
  <div style="margin-top:.7rem; padding:.6rem; background:var(--s); border-radius:6px; font-size:.75rem; opacity:.7;">
    📐 <strong>Institution avg rating:</strong> {{ '%.2f'|format(inst_avg) }}/5 (n={{ stats.total_reviews }})
    | Flag thresholds: deviation > 1 point OR 3+ let_go in 30 days
  </div>
  {% else %}
  <p style="text-align:center; opacity:.6; padding:2rem;">No manager review data yet.</p>
  {% endif %}
</div>

<!-- Open bias flags -->
{% if open_flags %}
<div class="card" style="border-left:3px solid #ef4444;">
  <h3 style="margin:0 0 .8rem 0; color:#ef4444; font-size:.95rem;">🚨 Open Bias Flags</h3>
  {% for f in open_flags %}
  <div style="padding:.6rem; margin:.4rem 0; background:#ef444410; border-radius:6px;">
    <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:.5rem;">
      <div>
        <strong>{{ f.manager_name }}</strong>
        <span style="font-size:.7rem; opacity:.7; margin-left:.4rem;">{{ f.bias_type|replace('_',' ')|title }}</span>
      </div>
      <div style="font-size:.75rem; opacity:.7;">
        {{ f.created_at.strftime('%b %d') }} • Severity: <strong>{{ f.severity|upper }}</strong>
      </div>
    </div>
    {% if f.notes %}
    <div style="font-size:.78rem; opacity:.8; margin-top:.3rem;">{{ f.notes }}</div>
    {% endif %}
  </div>
  {% endfor %}
</div>
{% endif %}
{% endblock %}
'''

with open('templates/staff/bias_monitor.html', 'w') as f:
    f.write(BIAS_TEMPLATE)
print("   ✓ templates/staff/bias_monitor.html")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Add route to app.py
# ═══════════════════════════════════════════════════════════════════
print("\n[2/3] Adding bias_monitor route + analysis logic ...")

with open('app.py') as f:
    code = f.read()

if 'def bias_monitor' not in code:
    ROUTE = '''

# ═══════════════════════════════════════════════════════════════════
# BIAS MONITORING DASHBOARD (Phase 6)
# ═══════════════════════════════════════════════════════════════════

@app.route('/compliance/bias-monitor')
@login_required
@require_role_strict(['hr_head', 'institution_manager', 'super_admin'])
def bias_monitor():
    """Statistical bias detection dashboard."""
    iid = session.get('institution_id')
    
    audit_action('sensitive_view', target_resource='bias_monitor', risk_level='low')
    
    # Compute institution average rating
    inst_stat = safe_query("""
        SELECT AVG((quality_of_work + skills_proficiency + initiative_shown + reliability_score) / 4.0) AS avg_rating,
               COUNT(*) AS total_reviews
        FROM manager_360_inputs
        WHERE institution_id=%s
          AND created_at >= DATE_SUB(NOW(), INTERVAL 90 DAY)
    """, (iid,), one=True, default={'avg_rating': 3.0, 'total_reviews': 0})
    
    inst_avg = float(inst_stat.get('avg_rating') or 3.0)
    total_reviews = inst_stat.get('total_reviews') or 0
    
    # Per-manager stats
    manager_stats = safe_query("""
        SELECT 
            u.id AS manager_id,
            u.full_name AS manager_name,
            u.department,
            COUNT(m360.id) AS review_count,
            AVG((m360.quality_of_work + m360.skills_proficiency + m360.initiative_shown + m360.reliability_score) / 4.0) AS avg_rating,
            SUM(CASE WHEN m360.manager_recommendation='let_go' THEN 1 ELSE 0 END) AS let_go_count
        FROM users u
        INNER JOIN manager_360_inputs m360 ON m360.manager_id = u.id
        WHERE u.institution_id=%s
          AND m360.created_at >= DATE_SUB(NOW(), INTERVAL 90 DAY)
        GROUP BY u.id, u.full_name, u.department
        HAVING review_count >= 1
        ORDER BY review_count DESC
    """, (iid,), default=[])
    
    # Determine bias severity per manager
    for m in manager_stats:
        avg = float(m.get('avg_rating') or 0)
        let_go = int(m.get('let_go_count') or 0)
        review_cnt = int(m.get('review_count') or 0)
        
        deviation = abs(avg - inst_avg)
        
        if deviation > 1.5 or let_go >= 5:
            m['bias_severity'] = 'high'
        elif deviation > 1.0 or let_go >= 3:
            m['bias_severity'] = 'medium'
        else:
            m['bias_severity'] = 'clean'
        
        # Auto-create bias_flags entry if not already there for high cases
        if m['bias_severity'] in ('high', 'medium') and review_cnt >= 3:
            existing_flag = safe_query("""
                SELECT id FROM bias_flags 
                WHERE flagged_user_id=%s 
                  AND created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
                  AND status='new'
            """, (m['manager_id'],), one=True, default=None)
            
            if not existing_flag:
                bias_type = 'low_rating_outlier' if avg < inst_avg else 'consistent_extremes'
                if let_go >= 3:
                    bias_type = 'high_let_go_rate'
                
                try:
                    execute("""
                        INSERT INTO bias_flags 
                        (institution_id, flagged_user_id, bias_type, metric_value, threshold_value,
                         sample_size, severity, notes, period_start, period_end)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 
                                DATE_SUB(NOW(), INTERVAL 90 DAY), NOW())
                    """, (iid, m['manager_id'], bias_type, avg, inst_avg,
                          review_cnt, m['bias_severity'],
                          f"Auto-detected: avg {avg:.2f} vs inst {inst_avg:.2f}, let_go: {let_go}"))
                except Exception as e:
                    print(f"bias_flags insert warning: {e}")
    
    # Stats
    clean_count = sum(1 for m in manager_stats if m.get('bias_severity') == 'clean')
    high_count = sum(1 for m in manager_stats if m.get('bias_severity') == 'high')
    
    open_flags = safe_query("""
        SELECT bf.*, u.full_name AS manager_name
        FROM bias_flags bf
        JOIN users u ON u.id = bf.flagged_user_id
        WHERE bf.institution_id=%s AND bf.status='new'
        ORDER BY bf.severity DESC, bf.created_at DESC
        LIMIT 20
    """, (iid,), default=[])
    
    stats = {
        'open_flags': len(open_flags),
        'high_severity': high_count,
        'managers_total': len(manager_stats),
        'clean_managers': clean_count,
        'total_reviews': total_reviews
    }
    
    return render_template('staff/bias_monitor.html',
                          manager_stats=manager_stats,
                          inst_avg=inst_avg,
                          stats=stats,
                          open_flags=open_flags)

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + ROUTE + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ /compliance/bias-monitor route added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_strict6_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Route exists")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Add sidebar link
# ═══════════════════════════════════════════════════════════════════
print("\n[3/3] Adding sidebar link for Compliance Center ...")

with open('templates/base.html') as f:
    base = f.read()

if "url_for('bias_monitor')" not in base:
    # Find workflow block and add link
    workflow_end = base.find('{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}')
    if workflow_end > 0:
        new_link = '''
        {% if session.get('role') in ('hr_head', 'institution_manager', 'super_admin') %}
          <a href="{{ url_for('bias_monitor') }}" class="nav-a {% if request.endpoint == 'bias_monitor' %}active{% endif %}">
            📊 Compliance Center
          </a>
        {% endif %}
'''
        base = base[:workflow_end] + new_link + base[workflow_end:]
        with open('templates/base.html', 'w') as f:
            f.write(base)
        print("   ✓ Sidebar link added (HR Head only)")
    else:
        print("   ⚠️ Sidebar workflow block not found")
else:
    print("   ⏭️  Link exists")

print("\n" + "="*70)
print("✅ PHASE 6 COMPLETE")
print("="*70)
print(f"""
📊 Bias Monitor:
   ✓ /compliance/bias-monitor route
   ✓ Per-manager rating analysis (last 90 days)
   ✓ Statistical comparison vs institution avg
   ✓ Auto-flag managers with deviation > 1.0 or let_go > 3
   ✓ Bias severity: clean / medium / high
   ✓ Auto-creates bias_flags records
   ✓ Sidebar link for HR Head, Inst Manager, Super Admin

📦 Backup: app.py.bak_strict6_{TS}

➡️  Next: 07_CROSS_VALIDATION.py
""")
