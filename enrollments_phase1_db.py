#!/usr/bin/env python3
"""
ChurnSense V4.0 — Course Enrollments Feature
================================================
PHASE 1: DB Migration
Adds enrollment tracking to declared_activities table.

New columns:
  - status ENUM('completed','enrolled','in_progress','completed_no_cert')
  - provider VARCHAR(100)
  - enrollment_url VARCHAR(500)
  - expected_completion DATE
  - verified_by INT NULL (HoD user_id)
  - verified_at TIMESTAMP NULL
  - verification_notes VARCHAR(255)

Run: python3 enrollments_phase1_db.py
"""

import subprocess
import sys
from datetime import datetime

DOCKER_CONTAINER = "churn_mysql_v2"
DB_USER = "root"
DB_PASS = "root1234"
DB_NAME = "churn_db_v2"

TS = datetime.now().strftime("%Y%m%d_%H%M%S")


def run_sql(sql, label=""):
    cmd = [
        'docker', 'exec', DOCKER_CONTAINER,
        'mysql', f'-u{DB_USER}', f'-p{DB_PASS}', DB_NAME,
        '-e', sql
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    if r.returncode != 0 and 'Duplicate column' not in r.stderr and 'already exists' not in r.stderr:
        print(f"❌ {label}: {r.stderr}")
        return False
    if 'Duplicate column' in r.stderr or 'already exists' in r.stderr:
        print(f"⏭️  {label}: already exists, skipped")
    else:
        print(f"✅ {label}")
    return True


def check_column(col_name):
    sql = f"SELECT 1 FROM information_schema.columns WHERE table_schema='{DB_NAME}' AND table_name='declared_activities' AND column_name='{col_name}';"
    cmd = ['docker', 'exec', DOCKER_CONTAINER,
           'mysql', f'-u{DB_USER}', f'-p{DB_PASS}', DB_NAME, '--batch', '-e', sql]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    return '1' in r.stdout


print("="*70)
print(f"🚀 ChurnSense V4.0 — Enrollments Phase 1 (DB) — {TS}")
print("="*70 + "\n")

# Step 0: Backup
print("📦 Creating DB backup...")
backup_path = f"/tmp/churn_enrollments_backup_{TS}.sql"
cmd = ['docker', 'exec', DOCKER_CONTAINER, 'mysqldump',
       f'-u{DB_USER}', f'-p{DB_PASS}', DB_NAME, 'declared_activities']
r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
if r.returncode == 0:
    with open(backup_path, 'w') as f:
        f.write(r.stdout)
    print(f"✅ Backup: {backup_path}\n")
else:
    print(f"⚠️  Backup warning: {r.stderr[:200]}\n")

# Step 1: Verify table exists
print("🔍 Checking declared_activities table...")
r = subprocess.run(
    ['docker', 'exec', DOCKER_CONTAINER, 'mysql', f'-u{DB_USER}', f'-p{DB_PASS}', DB_NAME,
     '-e', 'DESCRIBE declared_activities;'],
    capture_output=True, text=True
)
if r.returncode != 0:
    print(f"❌ Table declared_activities not found. Create it first.")
    sys.exit(1)
print("✅ Table exists\n")

# Step 2: Add columns
print("🛠️  Adding enrollment columns...\n")

migrations = [
    ("status",
     "ALTER TABLE declared_activities ADD COLUMN status ENUM('completed','enrolled','in_progress','completed_no_cert') NOT NULL DEFAULT 'completed' AFTER activity_type;"),
    ("provider",
     "ALTER TABLE declared_activities ADD COLUMN provider VARCHAR(100) DEFAULT NULL AFTER status;"),
    ("enrollment_url",
     "ALTER TABLE declared_activities ADD COLUMN enrollment_url VARCHAR(500) DEFAULT NULL AFTER provider;"),
    ("expected_completion",
     "ALTER TABLE declared_activities ADD COLUMN expected_completion DATE DEFAULT NULL AFTER enrollment_url;"),
    ("verified_by",
     "ALTER TABLE declared_activities ADD COLUMN verified_by INT DEFAULT NULL AFTER expected_completion;"),
    ("verified_at",
     "ALTER TABLE declared_activities ADD COLUMN verified_at TIMESTAMP NULL DEFAULT NULL AFTER verified_by;"),
    ("verification_notes",
     "ALTER TABLE declared_activities ADD COLUMN verification_notes VARCHAR(255) DEFAULT NULL AFTER verified_at;"),
]

for col_name, sql in migrations:
    if check_column(col_name):
        print(f"⏭️  {col_name}: exists")
    else:
        run_sql(sql, f"ADD {col_name}")

# Index
print()
run_sql(
    "ALTER TABLE declared_activities ADD INDEX idx_assessment_status (assessment_id, status);",
    "ADD INDEX idx_assessment_status"
)

# Step 3: Verify
print("\n🔎 Verification:")
verify_sql = (
    "SELECT column_name, column_type, is_nullable, column_default "
    f"FROM information_schema.columns WHERE table_schema='{DB_NAME}' "
    "AND table_name='declared_activities' "
    "AND column_name IN ('status','provider','enrollment_url','expected_completion',"
    "'verified_by','verified_at','verification_notes') ORDER BY ordinal_position;"
)
cmd = ['docker', 'exec', DOCKER_CONTAINER, 'mysql', f'-u{DB_USER}', f'-p{DB_PASS}', DB_NAME, '-e', verify_sql]
r = subprocess.run(cmd, capture_output=True, text=True)
print(r.stdout)

print("="*70)
print("🎉 Phase 1 (DB) DONE.")
print("="*70)
print("\nNext: python3 enrollments_phase2_backend.py")
