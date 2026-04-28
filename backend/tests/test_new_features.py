"""
Nextcore Agent - New Features Tests (Iteration 2)
Tests for CSV Import/Export, PDF Download, Email Sending, Notifications, WebSocket
"""
import pytest
import requests
import os
import uuid
import io
import csv
import asyncio
import websockets

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@nextcore.com"
ADMIN_PASSWORD = "admin123"


@pytest.fixture
def auth_token():
    """Get authentication token for protected endpoints"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    if response.status_code == 200:
        return response.json()["access_token"]
    pytest.skip("Authentication failed")


@pytest.fixture
def auth_headers(auth_token):
    """Get headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}


class TestCSVExport:
    """CSV Export endpoint tests"""
    
    def test_export_leads_csv(self, auth_headers):
        """Test GET /leads/export/csv returns valid CSV file"""
        response = requests.get(f"{BASE_URL}/api/leads/export/csv", headers=auth_headers)
        assert response.status_code == 200
        assert 'text/csv' in response.headers.get('Content-Type', '')
        assert 'attachment' in response.headers.get('Content-Disposition', '')
        
        # Parse CSV content
        content = response.content.decode('utf-8')
        reader = csv.DictReader(io.StringIO(content))
        rows = list(reader)
        
        # Verify CSV structure
        assert len(rows) > 0, "CSV should have data rows"
        expected_fields = ['name', 'email', 'company', 'industry', 'phone', 'linkedin_url', 'status', 'score']
        for field in expected_fields:
            assert field in reader.fieldnames, f"CSV should have {field} column"
        
        # Verify data integrity
        first_row = rows[0]
        assert first_row['name'], "Name should not be empty"
        assert first_row['email'], "Email should not be empty"
        print(f"✓ CSV export returned {len(rows)} leads with all required fields")
    
    def test_export_csv_unauthenticated(self):
        """Test CSV export requires authentication"""
        response = requests.get(f"{BASE_URL}/api/leads/export/csv")
        assert response.status_code == 401
        print("✓ CSV export correctly rejects unauthenticated requests")


class TestCSVImport:
    """CSV Import endpoint tests"""
    
    def test_import_leads_csv_success(self, auth_headers):
        """Test POST /leads/import/csv imports leads correctly"""
        # Create test CSV content
        unique_id = uuid.uuid4().hex[:6]
        csv_content = f"""name,email,company,industry,phone,linkedin_url,status,score
TEST_Import_{unique_id}_1,test_import_{unique_id}_1@testcorp.com,TestCorp,Software B2B,+1-555-0001,,new,50
TEST_Import_{unique_id}_2,test_import_{unique_id}_2@testcorp.com,TestCorp,Healthcare,+1-555-0002,,contacted,60"""
        
        files = {'file': ('test_leads.csv', csv_content, 'text/csv')}
        response = requests.post(
            f"{BASE_URL}/api/leads/import/csv",
            headers=auth_headers,
            files=files
        )
        
        assert response.status_code == 200
        data = response.json()
        assert 'imported' in data
        assert 'errors' in data
        assert data['imported'] == 2, f"Expected 2 imports, got {data['imported']}"
        assert len(data['errors']) == 0, f"Expected no errors, got {data['errors']}"
        print(f"✓ CSV import successful: {data['imported']} leads imported")
        
        # Verify leads were actually created
        leads_resp = requests.get(f"{BASE_URL}/api/leads?search=TEST_Import_{unique_id}", headers=auth_headers)
        leads = leads_resp.json()
        assert len(leads) >= 2, "Imported leads should be retrievable"
        print("✓ Imported leads verified in database")
    
    def test_import_csv_duplicate_email_rejected(self, auth_headers):
        """Test CSV import rejects duplicate emails"""
        # First, get an existing lead email
        leads_resp = requests.get(f"{BASE_URL}/api/leads", headers=auth_headers)
        existing_lead = leads_resp.json()[0]
        existing_email = existing_lead['email']
        
        # Try to import with duplicate email
        csv_content = f"""name,email,company,industry
Duplicate Test,{existing_email},DupeCorp,Software B2B"""
        
        files = {'file': ('test_dupe.csv', csv_content, 'text/csv')}
        response = requests.post(
            f"{BASE_URL}/api/leads/import/csv",
            headers=auth_headers,
            files=files
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data['imported'] == 0, "Duplicate email should not be imported"
        assert len(data['errors']) > 0, "Should have error for duplicate"
        assert 'already exists' in data['errors'][0].lower()
        print(f"✓ Duplicate email correctly rejected: {data['errors'][0]}")
    
    def test_import_csv_missing_required_fields(self, auth_headers):
        """Test CSV import handles missing required fields"""
        csv_content = """name,company,industry
NoEmail,TestCorp,Software B2B"""
        
        files = {'file': ('test_missing.csv', csv_content, 'text/csv')}
        response = requests.post(
            f"{BASE_URL}/api/leads/import/csv",
            headers=auth_headers,
            files=files
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data['imported'] == 0, "Row with missing email should not be imported"
        assert len(data['errors']) > 0, "Should have error for missing field"
        print(f"✓ Missing required fields correctly handled: {data['errors'][0]}")


class TestPDFDownload:
    """PDF Download endpoint tests"""
    
    def test_generate_and_download_pdf(self, auth_headers):
        """Test PDF generation creates actual downloadable file"""
        # Generate a new PDF
        unique_name = f"TEST_Report_{uuid.uuid4().hex[:6]}"
        gen_response = requests.post(f"{BASE_URL}/api/pdfs/generate", json={
            "name": unique_name,
            "type": "report",
            "company": "TestCorp",
            "industry": "Software B2B",
            "lead_name": "Test Lead"
        }, headers=auth_headers)
        
        assert gen_response.status_code == 200
        pdf_data = gen_response.json()
        assert pdf_data['status'] == 'ready'
        assert 'id' in pdf_data
        assert pdf_data['size_kb'] > 0, "PDF should have size"
        print(f"✓ PDF generated: {pdf_data['name']} ({pdf_data['size_kb']} KB)")
        
        # Download the PDF
        download_response = requests.get(
            f"{BASE_URL}/api/pdfs/{pdf_data['id']}/download",
            headers=auth_headers
        )
        
        assert download_response.status_code == 200
        assert 'application/pdf' in download_response.headers.get('Content-Type', '')
        assert 'attachment' in download_response.headers.get('Content-Disposition', '')
        
        # Verify it's actual PDF content (PDF magic bytes)
        content = download_response.content
        assert content[:4] == b'%PDF', "Downloaded content should be valid PDF"
        assert len(content) > 1000, "PDF should have substantial content"
        print(f"✓ PDF downloaded successfully: {len(content)} bytes, valid PDF format")
    
    def test_download_nonexistent_pdf(self, auth_headers):
        """Test downloading non-existent PDF returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/pdfs/nonexistent-id-12345/download",
            headers=auth_headers
        )
        assert response.status_code == 404
        print("✓ Non-existent PDF correctly returns 404")
    
    def test_pdf_types(self, auth_headers):
        """Test all PDF types generate correctly"""
        pdf_types = ['report', 'contract', 'proposal', 'invoice']
        
        for pdf_type in pdf_types:
            response = requests.post(f"{BASE_URL}/api/pdfs/generate", json={
                "name": f"TEST_{pdf_type.capitalize()}_{uuid.uuid4().hex[:4]}",
                "type": pdf_type,
                "company": "TestCorp",
                "industry": "Software B2B"
            }, headers=auth_headers)
            
            assert response.status_code == 200
            data = response.json()
            assert data['type'] == pdf_type
            assert data['status'] == 'ready'
            print(f"✓ PDF type '{pdf_type}' generated successfully")


class TestEmailSending:
    """Email sending endpoint tests (simulation mode)"""
    
    def test_email_config_status(self, auth_headers):
        """Test GET /email-config/status returns correct mode"""
        response = requests.get(f"{BASE_URL}/api/email-config/status", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        
        assert 'sendgrid_configured' in data
        assert 'mode' in data
        assert 'sender_email' in data
        
        # Without SendGrid key, should be in simulation mode
        assert data['mode'] in ['simulation', 'live']
        print(f"✓ Email config status: mode={data['mode']}, sendgrid_configured={data['sendgrid_configured']}")
    
    def test_send_email_simulation(self, auth_headers):
        """Test POST /emails/send works in simulation mode"""
        # Get a lead to send email to
        leads_resp = requests.get(f"{BASE_URL}/api/leads", headers=auth_headers)
        lead = leads_resp.json()[0]
        
        response = requests.post(f"{BASE_URL}/api/emails/send", json={
            "lead_id": lead['id'],
            "subject": "Test Email Subject",
            "message": "This is a test email message for testing purposes."
        }, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert 'email' in data
        assert 'send_result' in data
        
        email = data['email']
        assert email['subject'] == "Test Email Subject"
        assert email['to_email'] == lead['email']
        assert 'id' in email
        
        send_result = data['send_result']
        assert send_result['status'] in ['sent', 'simulated']
        print(f"✓ Email sent (mode: {send_result.get('provider', 'unknown')}): {email['subject']} to {email['to_email']}")
    
    def test_send_email_to_nonexistent_lead(self, auth_headers):
        """Test sending email to non-existent lead returns 404"""
        response = requests.post(f"{BASE_URL}/api/emails/send", json={
            "lead_id": "nonexistent-lead-id",
            "subject": "Test",
            "message": "Test"
        }, headers=auth_headers)
        
        assert response.status_code == 404
        print("✓ Email to non-existent lead correctly returns 404")


class TestNotifications:
    """Notifications endpoint tests"""
    
    def test_get_notifications(self, auth_headers):
        """Test GET /notifications returns notification list"""
        response = requests.get(f"{BASE_URL}/api/notifications", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        if len(data) > 0:
            notif = data[0]
            assert 'type' in notif
            assert 'message' in notif
            assert 'timestamp' in notif
        print(f"✓ GET /notifications returned {len(data)} notifications")
    
    def test_lead_creation_triggers_notification(self, auth_headers):
        """Test creating a lead triggers a notification"""
        # Get current notification count
        notifs_before = requests.get(f"{BASE_URL}/api/notifications", headers=auth_headers).json()
        count_before = len(notifs_before)
        
        # Create a new lead
        unique_id = uuid.uuid4().hex[:6]
        requests.post(f"{BASE_URL}/api/leads", json={
            "name": f"TEST_NotifLead_{unique_id}",
            "email": f"notif_test_{unique_id}@test.com",
            "company": "NotifTestCorp",
            "industry": "Software B2B"
        }, headers=auth_headers)
        
        # Check notifications increased
        import time
        time.sleep(0.5)  # Small delay for notification to be stored
        notifs_after = requests.get(f"{BASE_URL}/api/notifications", headers=auth_headers).json()
        
        # Find the lead_added notification
        lead_notifs = [n for n in notifs_after if n.get('type') == 'lead_added' and f'TEST_NotifLead_{unique_id}' in n.get('message', '')]
        assert len(lead_notifs) > 0, "Lead creation should trigger notification"
        print(f"✓ Lead creation triggered notification: {lead_notifs[0]['message']}")
    
    def test_mark_notifications_read(self, auth_headers):
        """Test POST /notifications/mark-read marks notifications as read"""
        # Get notifications
        notifs = requests.get(f"{BASE_URL}/api/notifications", headers=auth_headers).json()
        if len(notifs) == 0:
            pytest.skip("No notifications to mark as read")
        
        # Mark first notification as read
        notif_id = notifs[0].get('id') or notifs[0].get('_id_str')
        if not notif_id:
            pytest.skip("Notification has no ID")
        
        response = requests.post(f"{BASE_URL}/api/notifications/mark-read", json={
            "ids": [notif_id]
        }, headers=auth_headers)
        
        assert response.status_code == 200
        print(f"✓ Notification marked as read: {notif_id}")


class TestWebSocket:
    """WebSocket endpoint tests"""
    
    def test_websocket_connection(self):
        """Test WebSocket endpoint accepts connections"""
        ws_url = BASE_URL.replace('https://', 'wss://').replace('http://', 'ws://')
        
        async def test_ws():
            try:
                async with websockets.connect(f"{ws_url}/ws/notifications", close_timeout=5) as ws:
                    # Send ping
                    await ws.send("ping")
                    # Wait for pong
                    response = await asyncio.wait_for(ws.recv(), timeout=5)
                    assert response == "pong", f"Expected 'pong', got '{response}'"
                    return True
            except Exception as e:
                print(f"WebSocket test error: {e}")
                return False
        
        result = asyncio.get_event_loop().run_until_complete(test_ws())
        assert result, "WebSocket connection should work"
        print("✓ WebSocket connection successful, ping/pong working")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
