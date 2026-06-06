"""
═══════════════════════════════════════════════════════════════════════
PHASE 7: CROSS-VALIDATION (Self vs Manager Discrepancy)
═══════════════════════════════════════════════════════════════════════
Detects suspicious gaps between self-assessment and manager 360°.
Examples:
  - Self says wellbeing=5/5 but Manager says visible_disengagement=true
  - Self says growth=2 but Manager says retain_priority + bonus 800
  - Self overall 4.5/5 but Manager rec = let_go

Logs discrepancies as security incidents (`bias_pattern_detected`).
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔬 PHASE 7: Cross-Validation Engine")
print("="*70)

shutil.copy('app.py', f'app.py.bak_strict7_{TS}')

with open('app.py') as f:
    code = f.read()

if 'def cross_validate_self_vs_mgr' not in code:
    ENGINE = '''

# ═══════════════════════════════════════════════════════════════════
# CROSS-VALIDATION ENGINE (Phase 7)
# ═══════════════════════════════════════════════════════════════════

def cross_validate_self_vs_mgr(employee_id):
    """
    Compare latest self-assessment vs latest manager 360.
    Returns dict with discrepancy_score (0-1) + list of issues.
    """
    discrepancies = []
    discrepancy_score = 0.0
    
    try:
        # Latest self-assessment
        assess = safe_query("""
            SELECT id, overall_score, risk_level,
                   wellbeing_score, growth_score, connection_score, empowerment_score,
                   connection_q4
            FROM employee_self_assessments WHERE user_id=%s
            ORDER BY created_at DESC LIMIT 1
        """, (employee_id,), one=True, default=None)
        
        if not assess:
            return None
        
        # Latest manager 360
        mgr360 = safe_query("""
            SELECT quality_of_work, skills_proficiency, initiative_shown, reliability_score,
                   visible_disengagement, manager_recommendation, last_bonus_amount,
                   goal_achievement_pct
            FROM manager_360_inputs WHERE employee_id=%s
            ORDER BY created_at DESC LIMIT 1
        """, (employee_id,), one=True, default=None)
        
        if not mgr360:
            return None
        
        # ── Check 1: Self high wellbeing but manager sees disengagement ──
        wellbeing = float(assess.get('wellbeing_score') or 3)
        if wellbeing >= 4.0 and mgr360.get('visible_disengagement'):
            discrepancy_score += 0.4
            discrepancies.append({
                'type': 'wellbeing_vs_disengagement',
                'severity': 'high',
                'detail': f'Self wellbeing {wellbeing:.1f}/5 but manager observes disengagement',
                'recommendation': 'Schedule 1:1 to understand gap'
            })
        
        # ── Check 2: Self low growth but manager recommends retain_priority ──
        growth = float(assess.get('growth_score') or 3)
        if growth <= 2.5 and mgr360.get('manager_recommendation') == 'retain_priority':
            discrepancy_score += 0.3
            discrepancies.append({
                'type': 'growth_vs_recommendation',
                'severity': 'medium',
                'detail': f'Self growth {growth:.1f}/5 but manager wants to retain as priority',
                'recommendation': 'Discuss career path concerns'
            })
        
        # ── Check 3: High self-rating but manager wants let_go ──
        overall = float(assess.get('overall_score') or 3)
        if overall >= 4.0 and mgr360.get('manager_recommendation') == 'let_go':
            discrepancy_score += 0.5
            discrepancies.append({
                'type': 'self_high_mgr_let_go',
                'severity': 'critical',
                'detail': f'Self overall {overall:.1f}/5 but manager recommends termination',
                'recommendation': 'CRITICAL: Investigate manager bias or hidden issues'
            })
        
        # ── Check 4: eNPS high but performance low ──
        enps = int(assess.get('connection_q4') or 3)
        quality = int(mgr360.get('quality_of_work') or 3)
        if enps >= 4 and quality <= 2:
            discrepancy_score += 0.25
            discrepancies.append({
                'type': 'enps_vs_quality',
                'severity': 'medium',
                'detail': f'Would recommend workplace ({enps}/5) but quality of work is {quality}/5',
                'recommendation': 'Employee may need skills training'
            })
        
        # ── Check 5: Low self-rating but high goal achievement ──
        goal_pct = int(mgr360.get('goal_achievement_pct') or 70)
        if overall <= 2.5 and goal_pct >= 90:
            discrepancy_score += 0.2
            discrepancies.append({
                'type': 'low_self_high_goals',
                'severity': 'low',
                'detail': f'Low self-rating ({overall:.1f}/5) but {goal_pct}% goal achievement',
                'recommendation': 'May indicate imposter syndrome or undervaluing self'
            })
        
        # Log to security_incidents if significant
        if discrepancy_score >= 0.4:
            try:
                log_security_incident(
                    'bias_pattern_detected',
                    'high' if discrepancy_score >= 0.6 else 'medium',
                    f'Self vs Manager discrepancy detected for employee {employee_id}',
                    target_resource=f'employee:{employee_id}',
                    metadata={'score': discrepancy_score, 'issues': discrepancies}
                )
            except Exception:
                pass
        
        return {
            'discrepancy_score': round(min(1.0, discrepancy_score), 2),
            'discrepancies': discrepancies,
            'employee_id': employee_id
        }
    
    except Exception as e:
        print(f"cross_validate warning: {e}")
        return None


@app.route('/api/cross-validate/<int:employee_id>')
@login_required
@require_role_strict(['dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'])
def api_cross_validate(employee_id):
    """Run cross-validation between self-assessment and manager 360."""
    iid = session.get('institution_id')
    role = session.get('role')
    
    # Same institution check
    target_inst = safe_query("SELECT institution_id, department FROM users WHERE id=%s",
                            (employee_id,), one=True, default={})
    if target_inst.get('institution_id') != iid and role != 'super_admin':
        log_security_incident('cross_dept_access_attempt', 'high',
                             f'Cross-validate attempted on employee in different institution',
                             target_resource=f'employee:{employee_id}')
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    # Dept head must be same dept
    if role == 'dept_head':
        my_dept = safe_query("SELECT department FROM users WHERE id=%s", (session.get('user_id'),),
                            one=True, default={}).get('department')
        if target_inst.get('department') != my_dept:
            return jsonify({'success': False, 'message': 'Cross-department denied'}), 403
    
    result = cross_validate_self_vs_mgr(employee_id)
    audit_action('sensitive_view', target_employee_id=employee_id,
                target_resource='cross_validation',
                metadata={'discrepancy_score': result.get('discrepancy_score') if result else 0})
    
    if result is None:
        return jsonify({'success': True, 'has_data': False, 'message': 'Insufficient data (need both self-assessment and manager 360)'})
    
    return jsonify({'success': True, 'has_data': True, 'result': result})

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + ENGINE + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("\n✓ Cross-validation engine added")
        except SyntaxError as e:
            print(f"\n❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_strict7_{TS}', 'app.py')
            exit(1)
else:
    print("\n⏭️  Engine already exists")

print("\n" + "="*70)
print("✅ PHASE 7 COMPLETE")
print("="*70)
print(f"""
📊 Cross-Validation Engine:
   ✓ cross_validate_self_vs_mgr(employee_id) function
   ✓ 5 discrepancy checks:
       1. High wellbeing vs visible disengagement
       2. Low growth vs retain_priority recommendation
       3. High self-rating vs let_go recommendation
       4. High eNPS vs low quality of work
       5. Low self-rating vs high goal achievement
   ✓ Auto-logs to security_incidents if score >= 0.4
   ✓ API: /api/cross-validate/<employee_id>
   ✓ Cross-institution + cross-dept checks

📦 Backup: app.py.bak_strict7_{TS}

➡️  Next: 08_PERMISSION_HARDENING.py
""")
