#!/bin/bash
# ════════════════════════════════════════════════════════════
# PHASE E.2 — Pre-flight Checks
# ════════════════════════════════════════════════════════════

echo "═══════════════════════════════════════════════════"
echo "  PRE-FLIGHT CHECKS for generation_code"
echo "═══════════════════════════════════════════════════"

echo ""
echo "▶ 1. institutions schema:"
chmysql -e "DESCRIBE institutions;"

echo ""
echo "▶ 2. invitations schema:"
chmysql -e "DESCRIBE invitations;"

echo ""
echo "▶ 3. Institution id=38 details:"
chmysql -e "SELECT id, name, code FROM institutions WHERE id=38;"

echo ""
echo "▶ 4. Prediction-related tables (للتأكد من ML linkage):"
chmysql -e "SHOW TABLES LIKE '%prediction%';"
chmysql -e "SHOW TABLES LIKE '%employee%';"
chmysql -e "SHOW TABLES LIKE '%churn%';"

echo ""
echo "▶ 5. Existing generation_code column check (لازم يطلع فاضي):"
chmysql -e "SHOW COLUMNS FROM users LIKE 'generation_code';"

echo ""
echo "▶ 6. Current users count by status (baseline before tests):"
chmysql -e "SELECT COUNT(*) as total FROM users; SELECT role, status, COUNT(*) as cnt FROM users GROUP BY role, status;"

echo ""
echo "═══════════════════════════════════════════════════"
echo "  ✅ Pre-flight done — review outputs before ALTER"
echo "═══════════════════════════════════════════════════"
