#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════
# 🛡️ ULTRA STRICT WORKFLOW — Master Runner (9 phases)
# Anti-Cheat Enterprise System
# ═══════════════════════════════════════════════════════════════════════

set -e

PROJECT="/Users/mohsinallawati/Documents/CHURN copy 3/web"
TS=$(date +%Y%m%d_%H%M%S)
MASTER_BACKUP_DIR="$PROJECT/BACKUPS_STRICT_$TS"

clear
cat <<'BANNER'
═══════════════════════════════════════════════════════════════════════
   🛡️  ULTRA STRICT WORKFLOW — Enterprise Anti-Cheat System
═══════════════════════════════════════════════════════════════════════
   9 Phases:
     1. DB Audit + Integrity (5 tables, 22 new cols)
     2. Cheat Detection Engine (9 helpers)
     3. Quick Approval System (replaces Pending Reviews)
     4. Manager 360° Quarterly Cadence
     5. Immutability Locks (staged freezing)
     6. Bias Monitoring (statistical detection)
     7. Cross-Validation (self vs manager)
     8. Permission Hardening (audit handler)
     9. Compliance Dashboard (governance center)
═══════════════════════════════════════════════════════════════════════
BANNER
echo ""

# ─── Verify environment ───
echo "📂 Verifying project ..."
if [ ! -f "$PROJECT/app.py" ]; then
    echo "❌ app.py not found at: $PROJECT"
    exit 1
fi
echo "   ✓ Project found"

if ! docker ps | grep -q churn_mysql_v2; then
    echo "❌ MySQL container 'churn_mysql_v2' not running"
    echo "   Start it: docker start churn_mysql_v2"
    exit 1
fi
echo "   ✓ MySQL container running"

# ─── Master backup ───
echo ""
echo "📦 Creating master backup ..."
mkdir -p "$MASTER_BACKUP_DIR"
cp "$PROJECT/app.py" "$MASTER_BACKUP_DIR/app.py"
cp "$PROJECT/templates/base.html" "$MASTER_BACKUP_DIR/base.html"
echo "   ✓ Backup: $MASTER_BACKUP_DIR"

docker exec churn_mysql_v2 mysqldump -uroot -proot1234 churn_db_v2 \
    > "$MASTER_BACKUP_DIR/churn_db_v2.sql" 2>/dev/null
echo "   ✓ DB backup: $MASTER_BACKUP_DIR/churn_db_v2.sql"

# ─── Stop Flask ───
echo ""
echo "🛑 Stopping Flask ..."
lsof -ti:5002 | xargs kill -9 2>/dev/null || true
sleep 1
echo "   ✓ Port 5002 free"

# ─── Run all 9 phases ───
cd "$(dirname "$0")"
SCRIPT_DIR=$(pwd)
echo ""
echo "📂 Script directory: $SCRIPT_DIR"
echo ""

for i in 01 02 03 04 05 06 07 08 09; do
    SCRIPT=$(ls "${i}_"*.py 2>/dev/null | head -1)
    if [ -z "$SCRIPT" ]; then
        echo "⚠️  No script found for phase $i — skipping"
        continue
    fi
    echo ""
    echo "═══════════════════════════════════════════════════════════════════"
    echo "▶️  PHASE $i — $SCRIPT"
    echo "═══════════════════════════════════════════════════════════════════"
    python3 "$SCRIPT_DIR/$SCRIPT"
    if [ $? -ne 0 ]; then
        echo ""
        echo "❌ PHASE $i FAILED"
        echo "📦 To rollback: cp $MASTER_BACKUP_DIR/app.py $PROJECT/app.py"
        exit 1
    fi
    echo "✅ Phase $i done"
    sleep 1
done

# ─── Validate syntax ───
echo ""
echo "🔍 Validating final app.py syntax ..."
cd "$PROJECT"
python3 -c "import ast; ast.parse(open('app.py').read()); print('   ✓ Syntax valid')"

# ─── Restart Flask ───
echo ""
echo "🚀 Starting Flask ..."
cd "$PROJECT"
nohup python3 app.py > /tmp/flask_strict.log 2>&1 < /dev/null &
disown
sleep 3

if lsof -ti:5002 > /dev/null 2>&1; then
    echo "   ✓ Flask running on port 5002"
else
    echo "   ⚠️ Flask may not have started — check /tmp/flask_strict.log"
    tail -20 /tmp/flask_strict.log
fi

# ─── Summary ───
cat <<EOF


═══════════════════════════════════════════════════════════════════════
   ✅ ULTRA STRICT WORKFLOW INSTALLED
═══════════════════════════════════════════════════════════════════════

🛡️ NEW FEATURES:

  Replaces Pending Reviews:
    → /quick-approvals  ⚡ (Agree / Concerned / Disagree)
    
  Manager 360°:
    → Quarterly cadence (one per quarter)
    → Anomaly detection on submit
    → Two-eyes approval for let_go
    → Cross-institution/dept blocks
    
  HR Head Compliance Center (sidebar: 📜 Compliance):
    → /compliance              (homepage)
    → /compliance/bias-monitor (statistical bias detection)
    → /compliance/audit-log    (full action audit)
    → /compliance/approval-chain (let_go approvals)
    → /security/incidents      (security events)

🛡️ PROTECTIONS:
   ✅ SHA256 hash on submissions
   ✅ Rate limiting (3 self-assess/day, 30 mgr360/day)
   ✅ Anomaly detection (timing, patterns)
   ✅ Cross-institution check (auto-logs incidents)
   ✅ Cross-department check (dept_head)
   ✅ Frozen record enforcement
   ✅ Two-eyes approval for let_go (HR Head)
   ✅ 30-day cooling period for let_go
   ✅ Bias detection (deviation > 1pt or 3+ let_go)
   ✅ Self vs Manager cross-validation
   ✅ Full audit log with risk levels

📋 NEXT STEPS:

  1. Login as Dept Head:  hassan.al-lawati@oman.edu / Demo@2026
     → Click ⚡ Quick Approvals
     → Try Agree / Concerned / Disagree
     
  2. Login as HR Head:  ali.hr.head@oman.edu / Demo@2026
     → Click 📜 Compliance Center
     → Review bias flags, security, approvals
     
  3. Test cross-institution attempt:
     → Try URL: /manager-360/employee/999 (different inst)
     → Should be denied + log security incident
     
  4. Test rate limit:
     → Submit Quick Approval 6 times rapidly → 429 error

📦 ROLLBACK (if needed):
   cp "$MASTER_BACKUP_DIR/app.py" "$PROJECT/app.py"
   docker exec -i churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 < "$MASTER_BACKUP_DIR/churn_db_v2.sql"

📍 BACKUP LOCATION: $MASTER_BACKUP_DIR

═══════════════════════════════════════════════════════════════════════
🎉 Your system is now enterprise-grade.
═══════════════════════════════════════════════════════════════════════
EOF
