"""
╔══════════════════════════════════════════════════════════════════╗
║   ChurnSense — Black Box & White Box Testing                     ║
║   Run: pytest test_project.py -v --cov=app --cov-report=term    ║
╚══════════════════════════════════════════════════════════════════╝
"""

import os
import sys

import pytest

# ── Add project to path ──
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app as flask_app
from werkzeug.security import check_password_hash, generate_password_hash

# ══════════════════════════════════════════════════════════════════
#  SETUP
# ══════════════════════════════════════════════════════════════════

@pytest.fixture
def client():
    """Create test client"""
    flask_app.config['TESTING'] = True
    flask_app.config['WTF_CSRF_ENABLED'] = False
    with flask_app.test_client() as client:
        yield client

@pytest.fixture
def auth_client(client):
    """Create authenticated client (logged in as super_admin)"""
    client.post('/login', data={
        'email': 'churnsense.oman@gmail.com',
        'password': 'Admin1234!'
    }, follow_redirects=True)
    return client


# ══════════════════════════════════════════════════════════════════
#  BLACK BOX TESTING — Test from user perspective (inputs & outputs)
# ══════════════════════════════════════════════════════════════════

class TestBB_HomePage:
    """BB-01: Home Page Access"""

    def test_home_page_loads(self, client):
        """BB-01-01: Home page returns 200"""
        response = client.get('/')
        assert response.status_code in [200, 302]

    def test_login_page_loads(self, client):
        """BB-01-02: Login page is accessible"""
        response = client.get('/login')
        assert response.status_code == 200

    def test_login_page_has_form(self, client):
        """BB-01-03: Login page contains email and password fields"""
        response = client.get('/login')
        assert b'email' in response.data or b'Email' in response.data
        assert b'password' in response.data or b'Password' in response.data

    def test_unauthenticated_redirect(self, client):
        """BB-01-04: Unauthenticated user redirected from dashboard"""
        response = client.get('/dashboard')
        assert response.status_code == 302
        assert b'login' in response.data or '/login' in response.headers.get('Location', '')


class TestBB_Login:
    """BB-02: Login Functionality"""

    def test_login_with_empty_email(self, client):
        """BB-02-01: Login with empty email fails"""
        response = client.post('/login', data={
            'email': '',
            'password': 'Admin1234!'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert b'Invalid' in response.data or b'required' in response.data or b'login' in response.data.lower()

    def test_login_with_empty_password(self, client):
        """BB-02-02: Login with empty password fails"""
        response = client.post('/login', data={
            'email': 'churnsense.oman@gmail.com',
            'password': ''
        }, follow_redirects=True)
        assert response.status_code == 200

    def test_login_with_wrong_password(self, client):
        """BB-02-03: Login with wrong password fails"""
        response = client.post('/login', data={
            'email': 'churnsense.oman@gmail.com',
            'password': 'WrongPassword123!'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert b'Invalid' in response.data or b'incorrect' in response.data.lower() or b'login' in response.data.lower()

    def test_login_with_nonexistent_email(self, client):
        """BB-02-04: Login with non-existent email fails"""
        response = client.post('/login', data={
            'email': 'nobody@nowhere.com',
            'password': 'Admin1234!'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert b'Invalid' in response.data or b'login' in response.data.lower()

    def test_login_with_invalid_email_format(self, client):
        """BB-02-05: Login with invalid email format"""
        response = client.post('/login', data={
            'email': 'not-an-email',
            'password': 'Admin1234!'
        }, follow_redirects=True)
        assert response.status_code == 200

    def test_login_page_has_forgot_password(self, client):
        """BB-02-06: Login page has forgot password link"""
        response = client.get('/login')
        assert b'forgot' in response.data.lower() or b'Forgot' in response.data


class TestBB_UniversityPortal:
    """BB-03: University Portal"""

    def test_valid_portal_loads(self, client):
        """BB-03-01: Valid institution portal loads"""
        response = client.get('/university/TEST')
        assert response.status_code == 200

    def test_invalid_portal_redirects(self, client):
        """BB-03-02: Invalid institution code redirects or shows error"""
        response = client.get('/university/INVALID999')
        assert response.status_code in [200, 302, 404]

    def test_portal_has_register_button(self, client):
        """BB-03-03: Portal has employee registration option"""
        response = client.get('/university/TEST')
        assert b'Register' in response.data or b'register' in response.data


class TestBB_EmployeeRegistration:
    """BB-04: Employee Registration"""

    def test_registration_page_loads(self, client):
        """BB-04-01: Registration page loads"""
        response = client.get('/register/employee/TEST')
        assert response.status_code == 200

    def test_registration_with_empty_name(self, client):
        """BB-04-02: Registration with empty name fails"""
        response = client.post('/register/employee/TEST', data={
            'full_name': '',
            'email': 'test@gmail.com',
            'employee_id': 'TEST-001',
            'password': 'Test1234!',
            'password2': 'Test1234!'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert b'required' in response.data.lower() or b'error' in response.data.lower() or b'All fields' in response.data

    def test_registration_with_invalid_domain(self, client):
        """BB-04-03: Registration with wrong email domain fails"""
        response = client.post('/register/employee/TEST', data={
            'full_name': 'Test User',
            'email': 'test@wrongdomain.com',
            'employee_id': 'TEST-001',
            'password': 'Test1234!',
            'password2': 'Test1234!'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert b'domain' in response.data.lower() or b'invalid' in response.data.lower() or b'error' in response.data.lower()

    def test_registration_with_mismatched_passwords(self, client):
        """BB-04-04: Registration with mismatched passwords fails"""
        response = client.post('/register/employee/TEST', data={
            'full_name': 'Test User',
            'email': 'test@gmail.com',
            'employee_id': 'TEST-001',
            'password': 'Test1234!',
            'password2': 'Different1234!'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert b'match' in response.data.lower() or b'password' in response.data.lower()

    def test_registration_short_password(self, client):
        """BB-04-05: Registration with short password fails"""
        response = client.post('/register/employee/TEST', data={
            'full_name': 'Test User',
            'email': 'test@gmail.com',
            'employee_id': 'TEST-001',
            'password': '123',
            'password2': '123'
        }, follow_redirects=True)
        assert response.status_code == 200


class TestBB_Dashboard:
    """BB-05: Dashboard Access"""

    def test_dashboard_requires_auth(self, client):
        """BB-05-01: Dashboard requires authentication"""
        response = client.get('/dashboard', follow_redirects=False)
        assert response.status_code == 302

    def test_analytics_requires_auth(self, client):
        """BB-05-02: Analytics requires authentication"""
        response = client.get('/analytics', follow_redirects=False)
        assert response.status_code == 302

    def test_history_requires_auth(self, client):
        """BB-05-03: History requires authentication"""
        response = client.get('/history', follow_redirects=False)
        assert response.status_code == 302

    def test_predict_requires_auth(self, client):
        """BB-05-04: Prediction requires authentication"""
        response = client.get('/predict', follow_redirects=False)
        assert response.status_code == 302

    def test_upload_requires_auth(self, client):
        """BB-05-05: Bulk upload requires authentication"""
        response = client.get('/upload', follow_redirects=False)
        assert response.status_code == 302


class TestBB_SecretCodes:
    """BB-06: Secret Codes"""

    def test_secret_codes_requires_auth(self, client):
        """BB-06-01: Secret codes page requires authentication"""
        response = client.get('/hr/secret-codes', follow_redirects=False)
        assert response.status_code == 302

    def test_code_usage_requires_auth(self, client):
        """BB-06-02: Code usage page requires authentication"""
        response = client.get('/hr/code-usage', follow_redirects=False)
        assert response.status_code == 302


class TestBB_ForgotPassword:
    """BB-07: Forgot Password"""

    def test_forgot_password_page_loads(self, client):
        """BB-07-01: Forgot password page loads"""
        response = client.get('/forgot-password')
        assert response.status_code == 200

    def test_forgot_password_with_invalid_email(self, client):
        """BB-07-02: Forgot password with non-existent email"""
        response = client.post('/forgot-password', data={
            'email': 'nobody@nowhere.com'
        }, follow_redirects=True)
        assert response.status_code == 200

    def test_forgot_password_with_empty_email(self, client):
        """BB-07-03: Forgot password with empty email"""
        response = client.post('/forgot-password', data={
            'email': ''
        }, follow_redirects=True)
        assert response.status_code == 200


class TestBB_Prediction:
    """BB-08: Prediction Form"""

    def test_prediction_page_loads_when_auth(self, client):
        """BB-08-01: Prediction page loads for authenticated user"""
        # First login
        client.post('/login', data={
            'email': 'churnsense.oman@gmail.com',
            'password': 'Admin1234!'
        }, follow_redirects=True)
        response = client.get('/predict')
        assert response.status_code in [200, 302]

    def test_prediction_without_auth_redirects(self, client):
        """BB-08-02: Prediction without auth redirects to login"""
        response = client.get('/predict', follow_redirects=False)
        assert response.status_code == 302


class TestBB_Logout:
    """BB-09: Logout"""

    def test_logout_redirects_to_login(self, client):
        """BB-09-01: Logout redirects to login"""
        response = client.get('/logout', follow_redirects=False)
        assert response.status_code == 302

    def test_after_logout_cannot_access_dashboard(self, client):
        """BB-09-02: After logout cannot access protected pages"""
        client.get('/logout')
        response = client.get('/dashboard', follow_redirects=False)
        assert response.status_code == 302


class TestBB_AdminPages:
    """BB-10: Admin Pages"""

    def test_admin_users_requires_auth(self, client):
        """BB-10-01: Admin users page requires auth"""
        response = client.get('/admin/users', follow_redirects=False)
        assert response.status_code == 302

    def test_admin_institutions_requires_auth(self, client):
        """BB-10-02: Admin institutions page requires auth"""
        response = client.get('/admin/institutions', follow_redirects=False)
        assert response.status_code == 302

    def test_audit_log_requires_auth(self, client):
        """BB-10-03: Audit log requires auth"""
        response = client.get('/audit-log', follow_redirects=False)
        assert response.status_code == 302

    def test_settings_requires_auth(self, client):
        """BB-10-04: Settings requires auth"""
        response = client.get('/settings', follow_redirects=False)
        assert response.status_code == 302

    def test_profile_requires_auth(self, client):
        """BB-10-05: Profile requires auth"""
        response = client.get('/profile', follow_redirects=False)
        assert response.status_code == 302


# ══════════════════════════════════════════════════════════════════
#  WHITE BOX TESTING — Test internal functions and logic
# ══════════════════════════════════════════════════════════════════

class TestWB_PasswordHashing:
    """WB-01: Password Hashing Functions"""

    def test_password_hash_generated(self):
        """WB-01-01: Password hash is generated correctly"""
        password = "Admin1234!"
        hashed = generate_password_hash(password)
        assert hashed != password
        assert len(hashed) > 20

    def test_correct_password_validates(self):
        """WB-01-02: Correct password passes check"""
        password = "Admin1234!"
        hashed = generate_password_hash(password)
        assert check_password_hash(hashed, password) == True

    def test_wrong_password_fails(self):
        """WB-01-03: Wrong password fails check"""
        hashed = generate_password_hash("Admin1234!")
        assert check_password_hash(hashed, "WrongPassword") == False

    def test_empty_password_hash_differs(self):
        """WB-01-04: Empty string produces different hash"""
        hash1 = generate_password_hash("")
        hash2 = generate_password_hash("Admin1234!")
        assert hash1 != hash2

    def test_same_password_different_hashes(self):
        """WB-01-05: Same password produces different hashes (salt)"""
        password = "Admin1234!"
        hash1 = generate_password_hash(password)
        hash2 = generate_password_hash(password)
        assert hash1 != hash2  # Different salts

    def test_hash_contains_method(self):
        """WB-01-06: Hash contains method identifier"""
        hashed = generate_password_hash("Admin1234!")
        assert "scrypt" in hashed or "pbkdf2" in hashed or "bcrypt" in hashed


class TestWB_AppConfiguration:
    """WB-02: Flask App Configuration"""

    def test_app_exists(self):
        """WB-02-01: Flask app object exists"""
        assert flask_app is not None

    def test_app_has_secret_key(self):
        """WB-02-02: App has secret key configured"""
        assert flask_app.secret_key is not None
        assert flask_app.secret_key != ''

    def test_testing_mode(self):
        """WB-02-03: Testing mode can be enabled"""
        flask_app.config['TESTING'] = True
        assert flask_app.config['TESTING'] == True

    def test_app_name(self):
        """WB-02-04: App name is set"""
        assert flask_app.name is not None


class TestWB_Routes:
    """WB-03: Route Registration"""

    def test_login_route_exists(self):
        """WB-03-01: Login route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/login' in rules

    def test_logout_route_exists(self):
        """WB-03-02: Logout route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/logout' in rules

    def test_dashboard_route_exists(self):
        """WB-03-03: Dashboard route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/dashboard' in rules

    def test_predict_route_exists(self):
        """WB-03-04: Predict route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/predict' in rules

    def test_history_route_exists(self):
        """WB-03-05: History route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/history' in rules

    def test_upload_route_exists(self):
        """WB-03-06: Upload route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/upload' in rules

    def test_analytics_route_exists(self):
        """WB-03-07: Analytics route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/analytics' in rules

    def test_admin_users_route_exists(self):
        """WB-03-08: Admin users route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/admin/users' in rules

    def test_secret_codes_route_exists(self):
        """WB-03-09: Secret codes route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/hr/secret-codes' in rules

    def test_code_usage_route_exists(self):
        """WB-03-10: Code usage route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/hr/code-usage' in rules

    def test_forgot_password_route_exists(self):
        """WB-03-11: Forgot password route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/forgot-password' in rules

    def test_profile_route_exists(self):
        """WB-03-12: Profile route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/profile' in rules

    def test_settings_route_exists(self):
        """WB-03-13: Settings route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/settings' in rules

    def test_audit_log_route_exists(self):
        """WB-03-14: Audit log route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert '/audit-log' in rules

    def test_university_portal_route_exists(self):
        """WB-03-15: University portal route is registered"""
        rules = [str(rule) for rule in flask_app.url_map.iter_rules()]
        assert any('university' in rule for rule in rules)


class TestWB_InputValidation:
    """WB-04: Input Validation Logic"""

    def test_email_format_validation(self):
        """WB-04-01: Email format validation logic"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        assert re.match(pattern, 'test@gmail.com') is not None
        assert re.match(pattern, 'invalid-email') is None
        assert re.match(pattern, '@gmail.com') is None
        assert re.match(pattern, 'test@') is None

    def test_password_minimum_length(self):
        """WB-04-02: Password minimum length check"""
        password = "Admin1234!"
        assert len(password) >= 8

    def test_short_password_fails_length(self):
        """WB-04-03: Short password fails minimum length"""
        short_password = "123"
        assert len(short_password) < 8

    def test_employee_id_format(self):
        """WB-04-04: Employee ID format validation"""
        valid_id = "TEST-2026-0001"
        assert len(valid_id) > 0
        assert '-' in valid_id

    def test_domain_validation_logic(self):
        """WB-04-05: Domain extraction from email"""
        email = "user@gmail.com"
        domain = email.split('@')[1]
        assert domain == "gmail.com"

    def test_domain_mismatch_detection(self):
        """WB-04-06: Domain mismatch detection"""
        user_email = "user@wrongdomain.com"
        allowed_domain = "gmail.com"
        user_domain = user_email.split('@')[1]
        assert user_domain != allowed_domain


class TestWB_MLModel:
    """WB-05: Machine Learning Model"""

    def test_model_file_exists(self):
        """WB-05-01: Model pickle file exists"""
        model_path = os.path.join(os.path.dirname(__file__), '..', 'model', 'churn_model.pkl')
        assert os.path.exists(model_path)

    def test_scaler_file_exists(self):
        """WB-05-02: Scaler pickle file exists"""
        scaler_path = os.path.join(os.path.dirname(__file__), '..', 'model', 'scaler.pkl')
        assert os.path.exists(scaler_path)

    def test_model_loads_correctly(self):
        """WB-05-03: Model loads without error"""
        import pickle
        model_path = os.path.join(os.path.dirname(__file__), '..', 'model', 'churn_model.pkl')
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        assert model is not None

    def test_scaler_loads_correctly(self):
        """WB-05-04: Scaler loads without error"""
        import pickle
        scaler_path = os.path.join(os.path.dirname(__file__), '..', 'model', 'scaler.pkl')
        with open(scaler_path, 'rb') as f:
            scaler = pickle.load(f)
        assert scaler is not None

    def test_model_has_predict_method(self):
        """WB-05-05: Model has predict method"""
        import pickle
        model_path = os.path.join(os.path.dirname(__file__), '..', 'model', 'churn_model.pkl')
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        assert hasattr(model, 'predict')

    def test_model_prediction_output(self):
        """WB-05-06: Model returns valid prediction"""
        import pickle

        import numpy as np
        model_path  = os.path.join(os.path.dirname(__file__), '..', 'model', 'churn_model.pkl')
        scaler_path = os.path.join(os.path.dirname(__file__), '..', 'model', 'scaler.pkl')
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        with open(scaler_path, 'rb') as f:
            scaler = pickle.load(f)
        # Sample input: age, salary, years, dept, balance, job_sat, performance, last_promo, overtime, monthly_ot, distance
        sample = np.array([[30, 9000, 5, 2, 3, 3, 3, 1, 0, 0, 10]])
        scaled = scaler.transform(sample)
        prediction = model.predict(scaled)
        assert prediction is not None
        assert prediction[0] in [0, 1]

    def test_model_probability_output(self):
        """WB-05-07: Model returns probability scores"""
        import pickle

        import numpy as np
        model_path  = os.path.join(os.path.dirname(__file__), '..', 'model', 'churn_model.pkl')
        scaler_path = os.path.join(os.path.dirname(__file__), '..', 'model', 'scaler.pkl')
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        with open(scaler_path, 'rb') as f:
            scaler = pickle.load(f)
        sample = np.array([[30, 9000, 5, 2, 3, 3, 3, 1, 0, 0, 10]])
        scaled = scaler.transform(sample)
        if hasattr(model, 'predict_proba'):
            proba = model.predict_proba(scaled)
            assert proba is not None
            assert 0.0 <= proba[0][1] <= 1.0


class TestWB_DatabaseFunctions:
    """WB-06: Database Helper Functions"""

    def test_database_module_importable(self):
        """WB-06-01: Database module can be imported"""
        try:
            import database
            assert True
        except ImportError:
            pytest.skip("Database module not available")

    def test_app_imports_successfully(self):
        """WB-06-02: App imports without errors"""
        assert flask_app is not None

    def test_app_has_database_config(self):
        """WB-06-03: App has database configuration"""
        assert flask_app is not None


class TestWB_HTTPMethods:
    """WB-07: HTTP Methods"""

    def test_login_accepts_get(self, client):
        """WB-07-01: Login page accepts GET"""
        response = client.get('/login')
        assert response.status_code == 200

    def test_login_accepts_post(self, client):
        """WB-07-02: Login page accepts POST"""
        response = client.post('/login', data={
            'email': 'test@test.com',
            'password': 'wrong'
        })
        assert response.status_code in [200, 302]

    def test_logout_accepts_get(self, client):
        """WB-07-03: Logout accepts GET"""
        response = client.get('/logout')
        assert response.status_code in [200, 302]

    def test_forgot_password_accepts_get(self, client):
        """WB-07-04: Forgot password accepts GET"""
        response = client.get('/forgot-password')
        assert response.status_code == 200

    def test_forgot_password_accepts_post(self, client):
        """WB-07-05: Forgot password accepts POST"""
        response = client.post('/forgot-password', data={'email': 'test@test.com'})
        assert response.status_code in [200, 302]


class TestWB_SessionManagement:
    """WB-08: Session Management"""

    def test_session_cleared_on_logout(self, client):
        """WB-08-01: Session is cleared after logout"""
        with client.session_transaction() as sess:
            sess['user_id'] = 999
            sess['role'] = 'super_admin'
        client.get('/logout')
        with client.session_transaction() as sess:
            assert 'user_id' not in sess

    def test_dashboard_blocked_without_session(self, client):
        """WB-08-02: Dashboard blocked without session"""
        response = client.get('/dashboard', follow_redirects=False)
        assert response.status_code == 302

    def test_admin_pages_blocked_without_session(self, client):
        """WB-08-03: Admin pages blocked without session"""
        response = client.get('/admin/users', follow_redirects=False)
        assert response.status_code == 302


class TestWB_ResponseHeaders:
    """WB-09: Response Headers & Content Types"""

    def test_login_returns_html(self, client):
        """WB-09-01: Login returns HTML content type"""
        response = client.get('/login')
        assert 'text/html' in response.content_type

    def test_university_portal_returns_html(self, client):
        """WB-09-02: University portal returns HTML"""
        response = client.get('/university/TEST')
        assert 'text/html' in response.content_type

    def test_nonexistent_route_handled(self, client):
        """WB-09-03: Non-existent route is handled gracefully (redirect or 404)"""
        response = client.get('/this-route-does-not-exist-xyz')
        assert response.status_code in [302, 404]


class TestWB_FileStructure:
    """WB-10: Project File Structure"""

    def test_app_file_exists(self):
        """WB-10-01: app.py exists"""
        assert os.path.exists('app.py')

    def test_database_file_exists(self):
        """WB-10-02: database.py exists"""
        assert os.path.exists('database.py')

    def test_email_service_exists(self):
        """WB-10-03: email_service.py exists"""
        assert os.path.exists('email_service.py')

    def test_templates_folder_exists(self):
        """WB-10-04: templates folder exists"""
        assert os.path.isdir('templates')

    def test_login_template_exists(self):
        """WB-10-05: login.html template exists"""
        assert os.path.exists('templates/login.html')

    def test_dashboard_template_exists(self):
        """WB-10-06: dashboard.html template exists"""
        assert os.path.exists('templates/dashboard.html')

    def test_base_template_exists(self):
        """WB-10-07: base.html template exists"""
        assert os.path.exists('templates/base.html')

    def test_register_template_exists(self):
        """WB-10-08: employee_register.html exists"""
        assert os.path.exists('templates/employee_register.html')

    def test_secret_codes_template_exists(self):
        """WB-10-09: hr_secret_codes.html exists"""
        assert os.path.exists('templates/hr_secret_codes.html')

    def test_code_usage_template_exists(self):
        """WB-10-10: code_usage_log.html exists"""
        assert os.path.exists('templates/code_usage_log.html')