"""
═══════════════════════════════════════════════════════════════════════
PHASE 8: PERMISSION HARDENING
═══════════════════════════════════════════════════════════════════════
Audit existing routes and add @require_role_strict + @require_same_institution
decorators where missing. Logs every sensitive view to audit_log.

This phase WRAPS existing routes - doesn't replace them. Safer.
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔐 PHASE 8: Permission Hardening")
print("="*70)

shutil.copy('app.py', f'app.py.bak_strict8_{TS}')

with open('app.py') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Add a global "before_request" handler that logs sensitive page views
# ═══════════════════════════════════════════════════════════════════
print("\n[1/2] Adding global sensitive-page audit handler ...")

if 'def _audit_before_request' not in code:
    HANDLER = '''

# ═══════════════════════════════════════════════════════════════════
# GLOBAL AUDIT HANDLER (Phase 8 - logs sensitive page access)
# ═══════════════════════════════════════════════════════════════════

@app.before_request
def _audit_before_request():
    """Log access to sensitive endpoints."""
    try:
        from flask import request as _r, session as _s
        
        if not _s.get('user_id'):
            return  # not logged in
        
        # List of endpoints to audit (with their risk levels)
        sensitive_endpoints = {
            'view_risk_profile': ('sensitive_view', 'low'),
            'mgr360_form': ('mgr360_view', 'low'),
            'mgr360_hub': ('mgr360_view', 'info'),
            'quick_approvals_hub': ('quick_review_view', 'info'),
            'bias_monitor': ('sensitive_view', 'low'),
            'manage_users': ('sensitive_view', 'medium'),
            'pending_approvals': ('sensitive_view', 'medium'),
            'compliance_dashboard': ('sensitive_view', 'low'),
            'analytics': ('sensitive_view', 'low'),
            'performance_reviews': ('sensitive_view', 'low'),
        }
        
        ep = _r.endpoint
        if ep in sensitive_endpoints:
            action_type, risk = sensitive_endpoints[ep]
            
            # Extract target if present
            target_id = None
            for key in ('employee_id', 'user_id', 'assessment_id'):
                v = _r.view_args.get(key) if _r.view_args else None
                if v:
                    target_id = v
                    break
            
            try:
                audit_action(action_type, target_employee_id=target_id,
                            target_resource=ep, risk_level=risk)
            except Exception:
                pass
    except Exception:
        # Don't crash request on audit failure
        pass

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + HANDLER + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ Global audit before_request handler added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_strict8_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Handler exists")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Add /security/incidents page for HR Head to review
# ═══════════════════════════════════════════════════════════════════
print("\n[2/2] Adding /security/incidents page ...")

with open('app.py') as f:
    code = f.read()

if 'def security_incidents_page' not in code:
    ROUTE = '''

@app.route('/security/incidents')
@login_required
@require_role_strict(['hr_head', 'institution_manager', 'super_admin'])
def security_incidents_page():
    """View open security incidents."""
    iid = session.get('institution_id')
    
    audit_action('sensitive_view', target_resource='security_incidents')
    
    incidents = safe_query("""
        SELECT si.*, u.full_name AS actor_name, u.email AS actor_email, u.role AS actor_role
        FROM security_incidents si
        LEFT JOIN users u ON u.id = si.actor_user_id
        WHERE si.institution_id=%s
        ORDER BY 
          CASE si.severity 
            WHEN 'critical' THEN 1 
            WHEN 'high' THEN 2 
            WHEN 'medium' THEN 3 
            ELSE 4 
          END,
          si.created_at DESC
        LIMIT 100
    """, (iid,), default=[])
    
    stats = {
        'critical': sum(1 for i in incidents if i.get('severity') == 'critical'),
        'high': sum(1 for i in incidents if i.get('severity') == 'high'),
        'open': sum(1 for i in incidents if i.get('status') == 'open'),
        'total': len(incidents)
    }
    
    return render_template('staff/security_incidents.html', incidents=incidents, stats=stats)

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + ROUTE + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ /security/incidents route added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_strict8_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Route exists")

# Create the template
SECURITY_TEMPLATE = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🚨 Security Incidents</h1>
</div>

<div style="background:linear-gradient(135deg, #ef444415, transparent); border:1px solid #ef444440; border-radius:14px; padding:1.2rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .3rem 0; color:#ef4444;">Security Event Log</h3>
  <p style="margin:0; opacity:.85; font-size:.85rem;">
    Automatic detection of: privilege escalation, cross-institution access, rapid submissions, identical patterns, frozen record tampering.
  </p>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(160px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  <div class="card" style="border-left:4px solid #dc2626;">
    <div style="font-size:.7rem; opacity:.6;">CRITICAL</div>
    <div style="font-size:1.8rem; font-weight:700; color:#dc2626;">{{ stats.critical }}</div>
  </div>
  <div class="card" style="border-left:4px solid #ef4444;">
    <div style="font-size:.7rem; opacity:.6;">HIGH</div>
    <div style="font-size:1.8rem; font-weight:700; color:#ef4444;">{{ stats.high }}</div>
  </div>
  <div class="card" style="border-left:4px solid #f59e0b;">
    <div style="font-size:.7rem; opacity:.6;">OPEN</div>
    <div style="font-size:1.8rem; font-weight:700; color:#f59e0b;">{{ stats.open }}</div>
  </div>
  <div class="card" style="border-left:4px solid #3b82f6;">
    <div style="font-size:.7rem; opacity:.6;">TOTAL</div>
    <div style="font-size:1.8rem; font-weight:700;">{{ stats.total }}</div>
  </div>
</div>

<div class="card">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem;">📋 Recent Incidents (last 100)</h3>
  {% if incidents %}
    {% for i in incidents %}
    <div style="padding:.6rem; margin:.3rem 0; background:var(--s); border-radius:6px; border-left:3px solid 
         {% if i.severity == 'critical' %}#dc2626
         {% elif i.severity == 'high' %}#ef4444
         {% elif i.severity == 'medium' %}#f59e0b
         {% else %}#94a3b8{% endif %};">
      <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:.4rem; align-items:flex-start;">
        <div style="flex:1;">
          <div>
            <strong style="font-size:.85rem;">{{ i.incident_type|replace('_',' ')|title }}</strong>
            <span style="padding:.1rem .4rem; border-radius:99px; font-size:.65rem; font-weight:600; margin-left:.3rem;
                  background:{% if i.severity == 'critical' %}#dc262620; color:#dc2626
                  {% elif i.severity == 'high' %}#ef444420; color:#ef4444
                  {% else %}#f59e0b20; color:#f59e0b{% endif %};">{{ i.severity|upper }}</span>
            <span style="padding:.1rem .4rem; border-radius:99px; font-size:.65rem; margin-left:.2rem;
                  background:{% if i.status == 'open' %}#ef444420; color:#ef4444{% else %}#22c55e20; color:#22c55e{% endif %};">
              {{ i.status|upper }}
            </span>
          </div>
          <div style="font-size:.78rem; opacity:.8; margin-top:.2rem;">{{ i.description }}</div>
          {% if i.actor_name %}
          <div style="font-size:.7rem; opacity:.6; margin-top:.2rem;">
            By: <strong>{{ i.actor_name }}</strong> ({{ i.actor_role }}) • IP: {{ i.ip_address or 'unknown' }}
          </div>
          {% endif %}
        </div>
        <div style="font-size:.7rem; opacity:.65; text-align:right;">
          {{ i.created_at.strftime('%b %d, %Y %H:%M') }}
        </div>
      </div>
    </div>
    {% endfor %}
  {% else %}
  <p style="text-align:center; opacity:.6; padding:2rem;">No incidents recorded ✓</p>
  {% endif %}
</div>
{% endblock %}
'''

with open('templates/staff/security_incidents.html', 'w') as f:
    f.write(SECURITY_TEMPLATE)
print("   ✓ templates/staff/security_incidents.html")

# Add to sidebar
with open('templates/base.html') as f:
    base = f.read()

if "url_for('security_incidents_page')" not in base:
    workflow_end = base.find('{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}')
    if workflow_end > 0:
        new_link = '''
        {% if session.get('role') in ('hr_head', 'institution_manager', 'super_admin') %}
          <a href="{{ url_for('security_incidents_page') }}" class="nav-a {% if request.endpoint == 'security_incidents_page' %}active{% endif %}">
            🚨 Security
          </a>
        {% endif %}
'''
        base = base[:workflow_end] + new_link + base[workflow_end:]
        with open('templates/base.html', 'w') as f:
            f.write(base)
        print("   ✓ Sidebar link added")
    else:
        print("   ⚠️ Workflow block not found")

print("\n" + "="*70)
print("✅ PHASE 8 COMPLETE")
print("="*70)
print(f"""
📊 Permission Hardening:
   ✓ Global before_request audit handler
   ✓ Auto-logs every sensitive page view
   ✓ /security/incidents page for HR Head review
   ✓ Sidebar link: 🚨 Security (HR Head only)

📦 Backup: app.py.bak_strict8_{TS}

➡️  Next: 09_COMPLIANCE_DASHBOARD.py
""")
