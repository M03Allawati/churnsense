
import os, sys
from pathlib import Path

# Run from /web directory
WEB = Path(__file__).parent.resolve()
sys.path.insert(0, str(WEB))

import pymysql

# Use same DB config from database.py
DB_CONFIG = {
    'host'       : os.environ.get('DB_HOST', '127.0.0.1'),
    'port'       : int(os.environ.get('DB_PORT', 3308)),
    'user'       : os.environ.get('DB_USER', 'churn_user'),
    'password'   : os.environ.get('DB_PASS', os.getenv('DB_PASS','')),
    'db'         : os.environ.get('DB_NAME', 'churn_db_v2'),
    'charset'    : 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit' : True,
}

# Statements to run (MySQL doesn't support IF NOT EXISTS for ADD COLUMN < 8.0.20 in all dists)
statements = [
    """CREATE TABLE IF NOT EXISTS employee_profiles (
        id              INT AUTO_INCREMENT PRIMARY KEY,
        institution_id  INT NOT NULL,
        employee_code   VARCHAR(30) NOT NULL,
        full_name       VARCHAR(120) NOT NULL,
        email           VARCHAR(120),
        phone           VARCHAR(30),
        department      VARCHAR(50)  NOT NULL,
        job_category    ENUM('academic','administrative','support') NOT NULL DEFAULT 'administrative',
        job_subtype     VARCHAR(80),
        date_of_employment DATE,
        years_at_company   INT,
        salary             DECIMAL(10,2),
        age                INT,
        supervisor_id   INT,
        created_by      INT,
        created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        is_active       TINYINT(1) DEFAULT 1,
        UNIQUE KEY uk_inst_code (institution_id, employee_code),
        INDEX idx_inst (institution_id),
        INDEX idx_supervisor (supervisor_id),
        INDEX idx_name (full_name)
    )""",
]

print("Running Phase 1 migration ...")
conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        for sql in statements:
            cur.execute(sql)
            print(f"  OK")

        # Add employee_profile_id column to predictions (if not exists)
        cur.execute(
            "SELECT COUNT(*) AS cnt FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'predictions' AND COLUMN_NAME = 'employee_profile_id'",
            (DB_CONFIG['db'],)
        )
        row = cur.fetchone()
        if row['cnt'] == 0:
            cur.execute("ALTER TABLE predictions ADD COLUMN employee_profile_id INT NULL AFTER created_by")
            print("  Added employee_profile_id column to predictions")
        else:
            print("  employee_profile_id already exists in predictions")
finally:
    conn.close()
print("Migration complete!")
