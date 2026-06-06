
import os
import pymysql

DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit': True,
}

create_sql = '''
CREATE TABLE IF NOT EXISTS performance_reviews (
    id                      INT AUTO_INCREMENT PRIMARY KEY,
    institution_id          INT NOT NULL,
    employee_profile_id     INT NULL,
    prediction_id           INT NULL,
    created_by              INT NOT NULL,

    -- Teaching (55%) - 6 items, rated 1-5
    teach_knowledge         TINYINT NULL,
    teach_preparation       TINYINT NULL,
    teach_materials         TINYINT NULL,
    teach_communication     TINYINT NULL,
    teach_examination       TINYINT NULL,
    teach_presentation      TINYINT NULL,

    -- Research (20%) - 4 numeric counters
    research_publications   INT DEFAULT 0,
    research_projects       INT DEFAULT 0,
    research_memberships    INT DEFAULT 0,
    research_affiliations   INT DEFAULT 0,

    -- Personal Effectiveness (20%) - 4 items, rated 1-5
    personal_planning       TINYINT NULL,
    personal_time           TINYINT NULL,
    personal_commitment     TINYINT NULL,
    personal_initiative     TINYINT NULL,

    -- Community Service (5%) - 3 numeric counters
    community_associations  INT DEFAULT 0,
    community_media         INT DEFAULT 0,
    community_committees    INT DEFAULT 0,

    -- Computed scores (0-100)
    teaching_score          DECIMAL(5,2) DEFAULT 0,
    research_score          DECIMAL(5,2) DEFAULT 0,
    personal_score          DECIMAL(5,2) DEFAULT 0,
    community_score         DECIMAL(5,2) DEFAULT 0,
    composite_score         DECIMAL(5,2) DEFAULT 0,
    performance_level       VARCHAR(30) NULL,

    -- Comments
    strengths_text          TEXT NULL,
    improvements_text       TEXT NULL,

    -- Audit
    created_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_inst (institution_id),
    INDEX idx_emp  (employee_profile_id),
    INDEX idx_pred (prediction_id)
)
'''

conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        cur.execute(create_sql)
        print('  performance_reviews table OK')

        # Add composite_score column to predictions (for ML to use later)
        cur.execute(
            "SELECT COUNT(*) AS cnt FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = 'churn_db_v2' "
            "AND TABLE_NAME = 'predictions' "
            "AND COLUMN_NAME = 'composite_score'"
        )
        if cur.fetchone()['cnt'] == 0:
            cur.execute(
                'ALTER TABLE predictions ADD COLUMN composite_score DECIMAL(5,2) NULL '
                'AFTER probability'
            )
            print('  Added composite_score column to predictions')
        else:
            print('  composite_score column already exists')
finally:
    conn.close()
print('Migration complete!')
