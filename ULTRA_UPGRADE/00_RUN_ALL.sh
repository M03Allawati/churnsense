#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════
# ChurnSense ULTRA UPGRADE — One-Click Runner
# ═══════════════════════════════════════════════════════════════════════
# Runs all 5 phases in order with safety checks

set -e  # exit on first error

PROJECT_DIR="/Users/mohsinallawati/Documents/CHURN copy 3/web"
UPGRADE_DIR="$(cd "$(dirname "$0")" && pwd)"
TS=$(date +%Y%m%d_%H%M%S)

echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║   🚀 CHURNSENSE ULTRA UPGRADE — GLOBAL ENTERPRISE EDITION 🚀         ║"
echo "║                                                                      ║"
echo "║   Aligns with: Microsoft Viva Glint, Workday Peakon, IBM HR         ║"
echo "║   Analytics — the 3 strongest global churn prediction platforms.    ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""

# Verify project directory
if [ ! -d "$PROJECT_DIR" ]; then
    echo "❌ Project directory not found: $PROJECT_DIR"
    exit 1
fi

cd "$PROJECT_DIR"

# Verify Docker is running
if ! docker ps | grep -q churn_mysql_v2; then
    echo "❌ Docker container 'churn_mysql_v2' not running"
    echo "   Start it with: docker start churn_mysql_v2"
    exit 1
fi

echo "✓ Project directory: $PROJECT_DIR"
echo "✓ MySQL container running"
echo ""

# Master backup
echo "📦 Creating master backup..."
cp app.py "app.py.bak_ultra_MASTER_$TS"
cp templates/base.html "templates/base.html.bak_ultra_MASTER_$TS"
echo "   ✓ app.py.bak_ultra_MASTER_$TS"
echo "   ✓ templates/base.html.bak_ultra_MASTER_$TS"
echo ""

# Stop Flask if running
echo "🛑 Stopping Flask (if running)..."
lsof -ti:5002 | xargs kill -9 2>/dev/null || true
sleep 1
echo ""

# Run each phase
for PHASE in "01_PHASE1_DB_SCHEMA.py" "02_PHASE2_SELF_ASSESSMENT_20Q.py" "03_PHASE3_MANAGER_360_INPUT.py" "04_PHASE4_RISK_DECOMPOSITION.py" "05_PHASE5_SEED_TEST_DATA.py"; do
    echo "╔══════════════════════════════════════════════════════════════════════╗"
    echo "║ Running: $PHASE"
    echo "╚══════════════════════════════════════════════════════════════════════╝"
    if python3 "$UPGRADE_DIR/$PHASE"; then
        echo ""
        echo "✅ $PHASE completed"
    else
        echo ""
        echo "❌ $PHASE FAILED. Aborting."
        echo ""
        echo "🔄 To rollback:"
        echo "   cp app.py.bak_ultra_MASTER_$TS app.py"
        echo "   cp templates/base.html.bak_ultra_MASTER_$TS templates/base.html"
        exit 1
    fi
    echo ""
    sleep 1
done

# Final restart
echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║                    🎉 ALL PHASES COMPLETE 🎉                          ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""
echo "🔄 Starting Flask..."
nohup python3 app.py > /tmp/flask.log 2>&1 < /dev/null &
disown
sleep 3

# Check if Flask started successfully
if lsof -ti:5002 > /dev/null; then
    echo "✅ Flask running on http://127.0.0.1:5002"
    echo ""
    echo "📝 Flask log:"
    tail -10 /tmp/flask.log
else
    echo "⚠️ Flask may not have started. Check /tmp/flask.log:"
    tail -20 /tmp/flask.log
fi

echo ""
echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║                      🧪 TEST INSTRUCTIONS 🧪                          ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""
echo "1. Hard refresh browser (Cmd+Shift+R)"
echo ""
echo "2. Test as STAFF MEMBER:"
echo "   Login: staff_com_1@testinst.om / Demo@2026"
echo "   • Visit /my-assessment → See new 20-question form"
echo "   • Submit assessment → Check 7 dimension scores"
echo ""
echo "3. Test as DEPT HEAD:"
echo "   Login: head_cs@testinst.om / Demo@2026"
echo "   • Sidebar: 'Manager 360°' link"
echo "   • Click team member → Fill 360° form"
echo "   • Submit → Risk auto-recalculates"
echo ""
echo "4. Test as HR HEAD:"
echo "   Login: hrhead@testinst.om / Demo@2026"
echo "   • Manager 360° → See institution-wide team"
echo "   • Visit /risk-profile/<employee_id> → See 5-dim breakdown"
echo ""
echo "5. View Risk Profile (any logged-in user):"
echo "   /risk-profile/<employee_id>"
echo ""
echo "🔄 If issues, rollback:"
echo "   cp app.py.bak_ultra_MASTER_$TS app.py"
echo "   cp templates/base.html.bak_ultra_MASTER_$TS templates/base.html"
echo "   lsof -ti:5002 | xargs kill -9; nohup python3 app.py > /tmp/flask.log 2>&1 < /dev/null & disown"
echo ""
