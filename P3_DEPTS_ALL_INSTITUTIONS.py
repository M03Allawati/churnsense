"""
🎯 PHASE 3 — Departments for ALL 38 Institutions
====================================================
Adds realistic departments per institution type:

  • Universities (SQU, GUtech) → academic depts
  • UTAS branches → technical depts
  • Colleges → specific depts

Smart detection based on institution name.
"""
import os
import pymysql

DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit': False,
}

# ═══════════════════════════════════════════════════════════════
# Department templates by institution type
# ═══════════════════════════════════════════════════════════════

UNIVERSITY_DEPTS = [
    # Academic - Engineering & Tech
    ('Computer Science', 'CS', 'academic',
     'Software engineering, algorithms, AI, data science'),
    ('Information Technology', 'IT', 'academic',
     'Networks, systems, cybersecurity, cloud'),
    ('Electrical Engineering', 'EE', 'academic',
     'Power systems, electronics, control engineering'),
    ('Mechanical Engineering', 'ME', 'academic',
     'Thermodynamics, materials, design'),
    ('Civil Engineering', 'CE', 'academic',
     'Structures, geotechnics, transportation'),

    # Academic - Sciences
    ('Mathematics', 'MATH', 'academic',
     'Pure math, applied math, statistics'),
    ('Physics', 'PHYS', 'academic',
     'Theoretical physics, applied physics, materials'),
    ('Chemistry', 'CHEM', 'academic',
     'Organic, inorganic, analytical chemistry'),
    ('Biology', 'BIO', 'academic',
     'Molecular biology, ecology, microbiology'),

    # Academic - Business & Arts
    ('Business Administration', 'BA', 'academic',
     'Management, marketing, entrepreneurship'),
    ('Economics', 'ECON', 'academic',
     'Macro, micro, development economics'),
    ('English Language', 'ENG', 'academic',
     'English literature, linguistics, teaching'),
    ('Arabic Language', 'ARAB', 'academic',
     'Arabic literature, linguistics, translation'),

    # Administrative
    ('Human Resources', 'HR', 'administrative',
     'Recruitment, employee relations, training'),
    ('Finance and Accounting', 'FIN', 'administrative',
     'Budgeting, accounting, financial planning'),
    ('Student Affairs', 'SA', 'administrative',
     'Admissions, registration, student services'),
    ('Quality Assurance', 'QA', 'administrative',
     'Accreditation, quality management, audits'),

    # Support
    ('IT Support', 'ITS', 'support',
     'Help desk, system maintenance, user support'),
    ('Library Services', 'LIB', 'support',
     'Library management, digital resources'),
    ('Facilities Management', 'FAC', 'support',
     'Maintenance, security, building services'),
]

UTAS_DEPTS = [
    # Academic - Technical (UTAS = applied tech focus)
    ('Information Technology', 'IT', 'academic',
     'Networks, systems administration, programming'),
    ('Engineering', 'ENG', 'academic',
     'Mechanical, electrical, civil applied engineering'),
    ('Business Studies', 'BUS', 'academic',
     'Accounting, marketing, management'),
    ('Applied Sciences', 'SCI', 'academic',
     'Applied math, applied chemistry, physics'),
    ('Fashion Design', 'FASH', 'academic',
     'Textile, fashion technology, design'),
    ('Pharmacy', 'PHARM', 'academic',
     'Pharmaceutical sciences, dispensing'),

    # Administrative
    ('Human Resources', 'HR', 'administrative',
     'Recruitment, training, employee services'),
    ('Finance and Accounting', 'FIN', 'administrative',
     'Budgeting, accounting'),
    ('Student Affairs', 'SA', 'administrative',
     'Admissions, registration'),

    # Support
    ('IT Support', 'ITS', 'support',
     'Help desk, technical support'),
    ('Library Services', 'LIB', 'support',
     'Library, digital resources'),
]

COLLEGE_DEPTS = [
    # Generic college template
    ('Information Technology', 'IT', 'academic',
     'IT programs and courses'),
    ('Business Administration', 'BA', 'academic',
     'Business and management'),
    ('English Language', 'ENG', 'academic',
     'English teaching and literature'),
    ('General Studies', 'GS', 'academic',
     'Foundation courses and general subjects'),
    ('Human Resources', 'HR', 'administrative',
     'Staff and recruitment'),
    ('Finance', 'FIN', 'administrative',
     'Finance and accounting'),
    ('Student Affairs', 'SA', 'administrative',
     'Student services'),
    ('IT Support', 'ITS', 'support',
     'Technical support'),
    ('Library Services', 'LIB', 'support',
     'Library and resources'),
]

MEDICAL_DEPTS = [
    ('Medicine', 'MED', 'medical', 'General medicine'),
    ('Nursing', 'NURS', 'medical', 'Nursing programs'),
    ('Pharmacy', 'PHARM', 'medical', 'Pharmaceutical sciences'),
    ('Dentistry', 'DENT', 'medical', 'Dental medicine'),
    ('Public Health', 'PH', 'medical', 'Population health, epidemiology'),
    ('Human Resources', 'HR', 'administrative', 'HR for medical staff'),
    ('Finance', 'FIN', 'administrative', 'Medical finance'),
    ('IT Support', 'ITS', 'support', 'Medical IT systems'),
    ('Library Services', 'LIB', 'support', 'Medical library'),
]


def get_dept_template(institution_name):
    """Smart classification of institution based on name."""
    name_lower = institution_name.lower()

    if any(kw in name_lower for kw in ['utas']):
        return UTAS_DEPTS, 'utas'
    elif any(kw in name_lower for kw in ['medical', 'medicine', 'health sciences', 'nursing']):
        return MEDICAL_DEPTS, 'medical'
    elif any(kw in name_lower for kw in ['university', 'gutech']):
        return UNIVERSITY_DEPTS, 'university'
    elif any(kw in name_lower for kw in ['college', 'institute']):
        return COLLEGE_DEPTS, 'college'
    else:
        return COLLEGE_DEPTS, 'default'


print("="*72)
print("  🎯 PHASE 3 — Departments for ALL 38 Institutions")
print("="*72 + "\n")

conn = pymysql.connect(**DB_CONFIG)
total_added = 0
total_skipped = 0

try:
    with conn.cursor() as cur:

        # Fetch all institutions
        cur.execute(
            "SELECT id, name FROM institutions WHERE is_active=1 ORDER BY id"
        )
        institutions = cur.fetchall()

        print(f"📊 Processing {len(institutions)} active institutions...\n")

        type_counts = {}

        for inst in institutions:
            iid = inst['id']
            name = inst['name']

            # Detect type
            dept_template, inst_type = get_dept_template(name)
            type_counts[inst_type] = type_counts.get(inst_type, 0) + 1

            # Check if already has departments
            cur.execute(
                "SELECT COUNT(*) AS c FROM departments WHERE institution_id=%s",
                (iid,)
            )
            existing = cur.fetchone()['c']

            if existing > 0:
                print(f"  ⏭️  {iid:>3} {name[:42]:<42} [{inst_type}] - has {existing} depts")
                total_skipped += existing
                continue

            # Insert departments
            added = 0
            for dept_name, code, category, desc in dept_template:
                try:
                    cur.execute(
                        "INSERT INTO departments "
                        "(institution_id, name, code, category, description) "
                        "VALUES (%s, %s, %s, %s, %s)",
                        (iid, dept_name, code, category, desc)
                    )
                    added += 1
                except pymysql.err.IntegrityError:
                    pass  # Duplicate (shouldn't happen but safe)

            print(f"  ✅ {iid:>3} {name[:42]:<42} [{inst_type}] - added {added} depts")
            total_added += added

        conn.commit()

        # Summary
        print("\n" + "─"*72)
        print("📊 Summary by Institution Type:")
        for t, c in type_counts.items():
            print(f"     {t:<15} {c:>3} institutions")

        print(f"\n  📊 Total departments added: {total_added}")
        print(f"  ⏭️  Total skipped (already had): {total_skipped}")

        # Show grand total
        cur.execute("SELECT COUNT(*) AS c FROM departments")
        grand_total = cur.fetchone()['c']
        print(f"  🌐 Total departments in DB now: {grand_total}")

except Exception as e:
    conn.rollback()
    print(f"\n❌ ERROR — rolled back: {e}")
    raise
finally:
    conn.close()

print("\n" + "="*72)
print("  ✅ PHASE 3 COMPLETE!")
print("="*72)
print("""
🎯 Next: Phase 4 will update UI templates to use dropdown
""")
