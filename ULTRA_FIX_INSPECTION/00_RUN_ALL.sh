#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════
# ChurnSense ULTRA FIX INSPECTION — One-Click Runner
# ═══════════════════════════════════════════════════════════════════════
# Applies all 5 fix phases identified in the ultra-inspection.

set -e

PROJECT_DIR="/Users/mohsinallawati/Documents/CHURN copy 3/web"
UPGRADE_DIR="$(cd "$(dirname "$0")" && pwd)"
TS=$(date +%Y%m%d_%H%M%S)

echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║   🛡️  CHURNSENSE ULTRA FIX INSPECTION                                ║"
echo "║                                                                      ║"
echo "║   Fixes all issues found in the 3-page inspection:                  ║"
echo "║   • Privacy violations (Manage Users, Salary, Bonus)                ║"
echo "║   • Logical clashes (Manager 360 vs DB)                             ║"
echo "║   • UX issues (transparency, defaults, grammar)                     ║"
echo "║   • Data quality (realistic correlated seeds)                       ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""

if [ ! -d "$PROJECT_DIR" ]; then
    echo "❌ Project directory not found: $PROJECT_DIR"
    exit 1
fi

cd "$PROJECT_DIR"

if ! docker ps | grep -q churn_mysql_v2; then
    echo "❌ Docker container 'churn_mysql_v2' not running"
    echo "   Start with: docker start churn_mysql_v2"
    exit 1
fi

echo "✓ Project: $PROJECT_DIR"
echo "✓ MySQL running"
echo ""

# Master backup
echo "📦 Master backup..."
cp app.py "app.py.bak_inspect_MASTER_$TS"
cp templates/base.html "templates/base.html.bak_inspect_MASTER_$TS"
[ -f templates/staff/dh_review_detail.html ] && cp templates/staff/dh_review_detail.html "templates/staff/dh_review_detail.html.bak_inspect_MASTER_$TS"
[ -f templates/staff/mgr360_form.html ] && cp templates/staff/mgr360_form.html "templates/staff/mgr360_form.html.bak_inspect_MASTER_$TS"
[ -f templates/staff/my_assessment.html ] && cp templates/staff/my_assessment.html "templates/staff/my_assessment.html.bak_inspect_MASTER_$TS"
echo "   ✓ All master backups created"
echo ""

# Stop Flask
echo "🛑 Stopping Flask..."
lsof -ti:5002 | xargs kill -9 2>/dev/null || true
sleep 1
echo ""

# Run each phase
for PHASE in "01_FIX_PRIVACY_SIDEBAR.py" "02_FIX_SALARY_PRIVACY.py" "03_FIX_DB_CLASH_360.py" "04_FIX_UX_TRANSPARENCY.py" "05_FIX_REALISTIC_SEED.py"; do
    echo "╔══════════════════════════════════════════════════════════════════════╗"
    echo "║ Running: $PHASE"
    echo "╚══════════════════════════════════════════════════════════════════════╝"
    if python3 "$UPGRADE_DIR/$PHASE"; then
        echo ""
        echo "✅ $PHASE completed"
    else
        echo ""
        echo "❌ $PHASE FAILED. Stopping."
        echo ""
        echo "🔄 ROLLBACK:"
        echo "   cp app.py.bak_inspect_MASTER_$TS app.py"
        echo "   cp templates/base.html.bak_inspect_MASTER_$TS templates/base.html"
        exit 1
    fi
    echo ""
    sleep 1
done

echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║              🎉 ALL FIXES APPLIED SUCCESSFULLY 🎉                     ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""

# Restart Flask
echo "🔄 Starting Flask..."
nohup python3 app.py > /tmp/flask.log 2>&1 < /dev/null &
disown
sleep 3

if lsof -ti:5002 > /dev/null; then
    echo "✅ Flask running on http://127.0.0.1:5002"
    echo ""
    echo "📝 Flask log (last 10 lines):"
    tail -10 /tmp/flask.log
else
    echo "⚠️ Flask may have failed. Check /tmp/flask.log:"
    tail -20 /tmp/flask.log
    exit 1
fi

echo ""
echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║                      🧪 TEST INSTRUCTIONS 🧪                          ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""
echo "Hard refresh: Cmd+Shift+R"
echo ""
echo "1. Test as DEPT HEAD (Hassan Al-Lawati):"
echo "   Login: head_cs@testinst.om / Demo@2026"
echo "   ✓ Sidebar should NOT show: 'Manage Users', 'Pending Approvals'"
echo "   ✓ Sidebar SHOULD show: Team Overview (not duplicate Dashboard)"
echo "   ✓ Open review page → NO salary visible"
echo "   ✓ Open Manager 360° form → bonus shows 🔒 Hidden — HR managed"
echo "   ✓ Manager 360° fields show '📊 Current DB value: X'"
echo "   ✓ Try submitting with all default ratings → warning appears"
echo ""
echo "2. Test as HR HEAD:"
echo "   Login: hrhead@testinst.om / Demo@2026"
echo "   ✓ HR Head SHOULD see: Pending Approvals"
echo "   ✓ Review page SHOULD show salary"
echo "   ✓ Manager 360° SHOULD show bonus field"
echo ""
echo "3. Test as STAFF:"
echo "   Login: staff_com_1@testinst.om / Demo@2026"
echo "   ✓ Self-Assessment shows privacy notice at top"
echo "   ✓ Sidebar minimal (no admin items)"
echo ""
echo "4. Check seed data quality (DB):"
echo "   ✓ Manager 360 records now logically correlated"
echo "   ✓ High performers have bonuses + retain_priority"
echo "   ✓ Low performers have 0 bonus + let_go"
echo ""
echo "🔄 If issues, full rollback:"
echo "   cp app.py.bak_inspect_MASTER_$TS app.py"
echo "   cp templates/base.html.bak_inspect_MASTER_$TS templates/base.html"
echo "   lsof -ti:5002 | xargs kill -9; nohup python3 app.py > /tmp/flask.log 2>&1 < /dev/null & disown"
echo ""
