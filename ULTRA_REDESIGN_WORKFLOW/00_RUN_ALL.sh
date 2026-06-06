#!/bin/bash
# ═══════════════════════════════════════════════════════════════════
# 🚀 ULTRA REDESIGN WORKFLOW — Master Runner
# ═══════════════════════════════════════════════════════════════════
# Installs the complete hybrid prediction redesign in 7 phases.
# Each phase backs up app.py before modifying.

set -e  # Exit on error

PROJECT="/Users/mohsinallawati/Documents/CHURN copy 3/web"
TS=$(date +%Y%m%d_%H%M%S)
BACKUPS_DIR="$PROJECT/BACKUPS_REDESIGN_$TS"

echo ""
echo "╔══════════════════════════════════════════════════════════════════╗"
echo "║         🚀 ULTRA REDESIGN WORKFLOW — Master Installer             ║"
echo "║         Hybrid Prediction with Auto + Manual Fields               ║"
echo "╚══════════════════════════════════════════════════════════════════╝"
echo ""

# ─────────────────────────────────────────────────────────────
# PRE-FLIGHT CHECKS
# ─────────────────────────────────────────────────────────────
echo "🔍 PRE-FLIGHT CHECKS"
echo "────────────────────────────────────────────────────────────────────"

if [ ! -d "$PROJECT" ]; then
    echo "❌ Project not found: $PROJECT"
    exit 1
fi
echo "   ✓ Project found"

if [ ! -f "$PROJECT/app.py" ]; then
    echo "❌ app.py not found"
    exit 1
fi
echo "   ✓ app.py found"

if ! docker ps --format '{{.Names}}' | grep -q "churn_mysql_v2"; then
    echo "❌ MySQL container 'churn_mysql_v2' is not running!"
    echo "   Start it: docker start churn_mysql_v2"
    exit 1
fi
echo "   ✓ MySQL container running"

# Quick DB connectivity test
if ! docker exec churn_mysql_v2 mysql -uroot -proot1234 -e "USE churn_db_v2; SELECT 1" >/dev/null 2>&1; then
    echo "❌ Cannot connect to churn_db_v2"
    exit 1
fi
echo "   ✓ Database accessible"

# ─────────────────────────────────────────────────────────────
# MASTER BACKUP
# ─────────────────────────────────────────────────────────────
echo ""
echo "📦 MASTER BACKUP"
echo "────────────────────────────────────────────────────────────────────"

mkdir -p "$BACKUPS_DIR"
cp "$PROJECT/app.py" "$BACKUPS_DIR/app.py.original"
echo "   ✓ app.py backed up"

if [ -f "$PROJECT/templates/base.html" ]; then
    cp "$PROJECT/templates/base.html" "$BACKUPS_DIR/base.html.original"
    echo "   ✓ base.html backed up"
fi

# DB dump
DB_BACKUP="$BACKUPS_DIR/churn_db_v2_pre_redesign.sql"
docker exec churn_mysql_v2 mysqldump -uroot -proot1234 churn_db_v2 > "$DB_BACKUP" 2>/dev/null
if [ -s "$DB_BACKUP" ]; then
    DB_SIZE=$(ls -lh "$DB_BACKUP" | awk '{print $5}')
    echo "   ✓ DB backup: $DB_BACKUP ($DB_SIZE)"
else
    echo "   ⚠️ DB backup failed (continuing anyway)"
fi

# ─────────────────────────────────────────────────────────────
# STOP FLASK (if running)
# ─────────────────────────────────────────────────────────────
echo ""
echo "🛑 STOPPING FLASK (if running)"
echo "────────────────────────────────────────────────────────────────────"

if lsof -ti:5002 >/dev/null 2>&1; then
    PIDS=$(lsof -ti:5002)
    echo "   ⏹  Stopping Flask on port 5002 (PID: $PIDS)"
    kill -15 $PIDS 2>/dev/null || true
    sleep 2
    if lsof -ti:5002 >/dev/null 2>&1; then
        kill -9 $(lsof -ti:5002) 2>/dev/null || true
        sleep 1
    fi
    echo "   ✓ Flask stopped"
else
    echo "   ⏭️  Flask not running"
fi

# ─────────────────────────────────────────────────────────────
# RUN PHASES SEQUENTIALLY
# ─────────────────────────────────────────────────────────────
cd "$PROJECT"

PHASES=(
    "01_DB_REDESIGN.py"
    "02_SIDE_BY_SIDE_REVIEW.py"
    "03_HYBRID_PREDICTION.py"
    "04_AUTO_ML_PREDICTION.py"
    "05_HR_OFFICER_AUDIT.py"
    "06_HR_HEAD_DECISION.py"
    "07_CLEANUP_MIGRATE.py"
)

for phase in "${PHASES[@]}"; do
    SCRIPT="$PROJECT/ULTRA_REDESIGN_WORKFLOW/$phase"
    if [ ! -f "$SCRIPT" ]; then
        echo ""
        echo "❌ Script not found: $SCRIPT"
        exit 1
    fi
    
    echo ""
    echo "════════════════════════════════════════════════════════════════════"
    echo "▶️  RUNNING: $phase"
    echo "════════════════════════════════════════════════════════════════════"
    
    if python3 "$SCRIPT"; then
        echo ""
        echo "   ✅ $phase completed successfully"
    else
        echo ""
        echo "   ❌ $phase FAILED"
        echo ""
        echo "🔙 ROLLBACK INSTRUCTIONS:"
        echo "   cp '$BACKUPS_DIR/app.py.original' '$PROJECT/app.py'"
        if [ -f "$BACKUPS_DIR/base.html.original" ]; then
            echo "   cp '$BACKUPS_DIR/base.html.original' '$PROJECT/templates/base.html'"
        fi
        echo "   docker exec -i churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 < '$DB_BACKUP'"
        exit 1
    fi
    
    # Brief pause between phases
    sleep 1
done

# ─────────────────────────────────────────────────────────────
# FINAL SYNTAX VALIDATION
# ─────────────────────────────────────────────────────────────
echo ""
echo "════════════════════════════════════════════════════════════════════"
echo "🔬 FINAL VALIDATION"
echo "════════════════════════════════════════════════════════════════════"

if python3 -c "import ast; ast.parse(open('$PROJECT/app.py').read())" 2>/dev/null; then
    echo "   ✅ app.py syntax: OK"
else
    echo "   ❌ app.py has syntax errors!"
    python3 -c "import ast; ast.parse(open('$PROJECT/app.py').read())" || true
    exit 1
fi

# Count new routes
ROUTE_COUNT=$(grep -cE "^def (dept_review_page|api_dept_review_submit|prediction_form_page|api_prediction_submit|hr_audits_hub|hr_officer_audit_page|api_hr_audit_submit|hr_decisions_hub|hr_head_decision_page|api_hr_decision_submit|dept_review_pending_list)" "$PROJECT/app.py" || true)
echo "   ✓ Redesign routes added: $ROUTE_COUNT"

# Count new templates
TEMPLATE_COUNT=0
for t in dept_review.html prediction_form.html hr_audits_hub.html hr_audit_detail.html hr_decisions_hub.html hr_head_decision.html dept_review_hub.html; do
    [ -f "$PROJECT/templates/staff/$t" ] && TEMPLATE_COUNT=$((TEMPLATE_COUNT + 1))
done
echo "   ✓ New templates: $TEMPLATE_COUNT/7"

# DB verification
echo "   🗄️  Database checks:"
docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e "
SELECT 'mgr_wellbeing column' AS check_name, 
       COUNT(*) AS result 
FROM information_schema.columns 
WHERE table_schema='churn_db_v2' AND table_name='manager_360_inputs' AND column_name='mgr_wellbeing';

SELECT 'intervention_plans table' AS check_name,
       COUNT(*) AS result
FROM information_schema.tables
WHERE table_schema='churn_db_v2' AND table_name='intervention_plans';

SELECT 'hr_head_decision column' AS check_name,
       COUNT(*) AS result
FROM information_schema.columns
WHERE table_schema='churn_db_v2' AND table_name='employee_self_assessments' AND column_name='hr_head_decision';
" 2>/dev/null | tail -n +1

# ─────────────────────────────────────────────────────────────
# START FLASK
# ─────────────────────────────────────────────────────────────
echo ""
echo "════════════════════════════════════════════════════════════════════"
echo "🚀 STARTING FLASK"
echo "════════════════════════════════════════════════════════════════════"

cd "$PROJECT"
nohup python3 app.py > /tmp/flask_redesign.log 2>&1 &
FLASK_PID=$!
echo "   ⏳ Flask starting (PID: $FLASK_PID)..."
sleep 4

if curl -s --max-time 3 http://localhost:5002 >/dev/null 2>&1; then
    echo "   ✅ Flask is running on http://localhost:5002"
else
    echo "   ⚠️ Flask may have errored. Check /tmp/flask_redesign.log"
    tail -30 /tmp/flask_redesign.log 2>/dev/null
fi

# ─────────────────────────────────────────────────────────────
# DONE
# ─────────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════════════════════════════╗"
echo "║                ✅ REDESIGN INSTALLATION COMPLETE!                  ║"
echo "╚══════════════════════════════════════════════════════════════════╝"
echo ""
echo "📍 New Routes:"
echo "   • /dept-reviews              — Dept Head review hub"
echo "   • /dept-review/<id>          — Side-by-side review"
echo "   • /prediction/<id>           — Hybrid prediction form"
echo "   • /hr-audits                 — HR Officer audit hub"
echo "   • /hr-audit/<id>             — HR Officer audit detail"
echo "   • /hr-decisions              — HR Head decision hub"
echo "   • /hr-decision/<id>          — HR Head final decision"
echo ""
echo "📦 Backups stored in: $BACKUPS_DIR"
echo ""
echo "🧪 TEST WORKFLOW:"
echo "   1. Login as staff (e.g., staff_member role)"
echo "      → Complete self-assessment"
echo "   2. Login as dept_head"
echo "      → /dept-reviews"
echo "      → Click 'Review →' for an assessment"
echo "      → Rate dimensions side-by-side"
echo "      → Submit and continue to prediction form"
echo "      → Fill manual fields, optionally override auto fields"
echo "      → Submit → ML auto-runs"
echo "   3. Login as hr_officer"
echo "      → /hr-audits"
echo "      → Validate, Send Back, or Flag Urgent"
echo "   4. Login as hr_head"
echo "      → /hr-decisions"
echo "      → Retain / Intervene (with plan) / Escalate"
echo ""
echo "🔙 ROLLBACK IF NEEDED:"
echo "   cp '$BACKUPS_DIR/app.py.original' '$PROJECT/app.py'"
echo "   docker exec -i churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 < '$DB_BACKUP'"
echo ""
