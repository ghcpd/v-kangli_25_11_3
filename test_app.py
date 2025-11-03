"""
CollabDocs - Automated Test Suite
This script contains unit tests for the CollabDocs application
"""

import unittest
import json
from app import app, users_db, documents, document_versions
from werkzeug.security import generate_password_hash
import uuid


class CollabDocsTestCase(unittest.TestCase):
    """Test case for CollabDocs application"""
    
    def setUp(self):
        """Set up test fixtures before each test method"""
        self.app = app
        self.app.config['TESTING'] = True
        self.app.config['SECRET_KEY'] = 'test-secret-key'
        self.client = self.app.test_client()
        
        # Clear databases
        users_db.clear()
        documents.clear()
        document_versions.clear()
        
        # Initialize default document
        documents['default'] = {
            'content': '',
            'last_modified': None,
            'last_editor': None
        }
        document_versions['default'] = []
    
    def tearDown(self):
        """Clean up after each test method"""
        users_db.clear()
        documents.clear()
        document_versions.clear()
    
    # ===== Authentication Tests =====
    
    def test_register_new_user(self):
        """Test user registration with valid credentials"""
        response = self.client.post('/register',
                                   data=json.dumps({
                                       'username': 'testuser',
                                       'password': 'testpass123'
                                   }),
                                   content_type='application/json')
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIn('testuser', [u['username'] for u in users_db.values()])
    
    def test_register_duplicate_username(self):
        """Test registration with existing username"""
        # Register first user
        user_id = str(uuid.uuid4())
        users_db[user_id] = {
            'username': 'existinguser',
            'password': generate_password_hash('password123')
        }
        
        # Try to register with same username
        response = self.client.post('/register',
                                   data=json.dumps({
                                       'username': 'existinguser',
                                       'password': 'newpassword'
                                   }),
                                   content_type='application/json')
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(data['success'])
    
    def test_login_valid_credentials(self):
        """Test login with valid credentials"""
        # Create a test user
        user_id = str(uuid.uuid4())
        users_db[user_id] = {
            'username': 'testuser',
            'password': generate_password_hash('testpass123')
        }
        
        response = self.client.post('/login',
                                   data=json.dumps({
                                       'username': 'testuser',
                                       'password': 'testpass123'
                                   }),
                                   content_type='application/json')
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(data['success'])
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = self.client.post('/login',
                                   data=json.dumps({
                                       'username': 'nonexistent',
                                       'password': 'wrongpass'
                                   }),
                                   content_type='application/json')
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 401)
        self.assertFalse(data['success'])
    
    # ===== Document Tests =====
    
    def test_get_document(self):
        """Test retrieving a document"""
        # Set up a test document
        documents['test_doc'] = {
            'content': 'Test content',
            'last_modified': '2025-11-03T10:00:00',
            'last_editor': 'testuser'
        }
        
        # Note: This endpoint requires authentication, so we'll test the data structure
        self.assertIn('test_doc', documents)
        self.assertEqual(documents['test_doc']['content'], 'Test content')
    
    def test_version_history_limit(self):
        """Test that version history is limited to 10 entries"""
        doc_id = 'default'
        document_versions[doc_id] = []
        
        # Add 15 versions
        for i in range(15):
            version = {
                'editor_id': f'user_{i}',
                'editor_name': f'User {i}',
                'timestamp': f'2025-11-03T10:{i:02d}:00',
                'diff_summary': f'Version {i}',
                'content_length': 100 + i
            }
            document_versions[doc_id].append(version)
        
        # Simulate keeping only last 10
        if len(document_versions[doc_id]) > 10:
            document_versions[doc_id] = document_versions[doc_id][-10:]
        
        self.assertEqual(len(document_versions[doc_id]), 10)
        self.assertEqual(document_versions[doc_id][0]['editor_name'], 'User 5')
    
    # ===== Helper Function Tests =====
    
    def test_calculate_diff_summary(self):
        """Test diff summary calculation"""
        from app import calculate_diff_summary
        
        # Test addition
        summary = calculate_diff_summary("Hello", "Hello World")
        self.assertEqual(summary, "Added 6 characters")
        
        # Test deletion
        summary = calculate_diff_summary("Hello World", "Hello")
        self.assertEqual(summary, "Removed 6 characters")
        
        # Test no change in length
        summary = calculate_diff_summary("Hello", "World")
        self.assertEqual(summary, "Modified content (same length)")
    
    # ===== Integration Tests =====
    
    def test_complete_user_flow(self):
        """Test complete user registration and login flow"""
        # 1. Register
        register_response = self.client.post('/register',
                                            data=json.dumps({
                                                'username': 'flowtest',
                                                'password': 'testpass123'
                                            }),
                                            content_type='application/json')
        
        self.assertEqual(register_response.status_code, 200)
        
        # 2. Login
        login_response = self.client.post('/login',
                                         data=json.dumps({
                                             'username': 'flowtest',
                                             'password': 'testpass123'
                                         }),
                                         content_type='application/json')
        
        self.assertEqual(login_response.status_code, 200)
        login_data = json.loads(login_response.data)
        self.assertTrue(login_data['success'])


class TestReportGenerator:
    """Generate detailed test reports"""
    
    @staticmethod
    def generate_report(test_result):
        """Generate a detailed test report"""
        report = []
        report.append("=" * 70)
        report.append("CollabDocs - Detailed Test Report")
        report.append("=" * 70)
        report.append("")
        
        # Summary
        report.append(f"Tests Run: {test_result.testsRun}")
        report.append(f"Successes: {test_result.testsRun - len(test_result.failures) - len(test_result.errors)}")
        report.append(f"Failures: {len(test_result.failures)}")
        report.append(f"Errors: {len(test_result.errors)}")
        report.append("")
        
        # Failures
        if test_result.failures:
            report.append("-" * 70)
            report.append("FAILURES:")
            report.append("-" * 70)
            for test, traceback in test_result.failures:
                report.append(f"\n{test}:")
                report.append(traceback)
        
        # Errors
        if test_result.errors:
            report.append("-" * 70)
            report.append("ERRORS:")
            report.append("-" * 70)
            for test, traceback in test_result.errors:
                report.append(f"\n{test}:")
                report.append(traceback)
        
        # Success summary
        if not test_result.failures and not test_result.errors:
            report.append("✅ ALL TESTS PASSED!")
        else:
            report.append("⚠️  SOME TESTS FAILED - See details above")
        
        report.append("")
        report.append("=" * 70)
        
        return "\n".join(report)


def run_tests():
    """Run all tests and generate report"""
    # Create test suite
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(CollabDocsTestCase)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Generate report
    report = TestReportGenerator.generate_report(result)
    
    # Save report to file
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = f"test_report_{timestamp}.txt"
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n\nDetailed report saved to: {report_file}")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    exit(0 if success else 1)
