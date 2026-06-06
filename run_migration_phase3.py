
import os
import pymysql
import sys

DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor, 'autocommit': True,
}

REVIEW_REQUESTS_SQL = """
CREATE TABLE IF NOT EXISTS review_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_profile_id INT NOT NULL,
    employee_user_id INT NULL,
    supervisor_user_id INT NULL,
    initiated_by INT NOT NULL,
    cycle_label VARCHAR(50) DEFAULT '2024/2025',
    deadline DATE NULL,
    status ENUM(
        'pending_self',
        'pending_supervisor',
        'finalized',
        'cancelled'
    ) DEFAULT 'pending_self',
    final_composite DECIMAL(5,2) NULL,
    final_level VARCHAR(30) NULL,
    has_discrepancy TINYINT(1) DEFAULT 0,
    discrepancy_notes TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    self_submitted_at TIMESTAMP NULL,
    finalized_at TIMESTAMP NULL,
    INDEX idx_inst (institution_id),
    INDEX idx_emp (employee_profile_id),
    INDEX idx_sup (supervisor_user_id),
    INDEX idx_status (status)
)
"""

REVIEW_AUDIT_SQL = """
CREATE TABLE IF NOT EXISTS review_audit (
    id INT AUTO_INCREMENT PRIMARY KEY,
    review_request_id INT NOT NULL,
    actor_user_id INT NULL,
    action VARCHAR(50),
    details TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_review (review_request_id)
)
"""

# Add supervisor rating columns to performance_reviews (mirror of self)
ALTER_SQLS = [
    "ALTER TABLE performance_reviews ADD COLUMN review_request_id INT NULL AFTER prediction_id",
    "ALTER TABLE performance_reviews ADD COLUMN rater_role ENUM('self','supervisor','hr_official') DEFAULT 'hr_official' AFTER created_by",
    "ALTER TABLE performance_reviews ADD COLUMN locked_at TIMESTAMP NULL",
]

conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        cur.execute(REVIEW_REQUESTS_SQL)
        print('  review_requests table OK')
        cur.execute(REVIEW_AUDIT_SQL)
        print('  review_audit table OK')

        for sql in ALTER_SQLS:
            col_match = sql.split('ADD COLUMN ')[1].split(' ')[0]
            cur.execute(
                "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='performance_reviews' "
                "AND COLUMN_NAME=%s", (col_match,)
            )
            if cur.fetchone()['c'] == 0:
                try:
                    cur.execute(sql)
                    print('  Added column: ' + col_match)
                except Exception as e:
                    print('  Could not add ' + col_match + ': ' + str(e))
            else:
                print('  Column ' + col_match + ' already exists')
finally:
    conn.close()
print('Migration complete!')
