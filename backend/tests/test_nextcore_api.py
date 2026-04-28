"""
Nextcore Agent API Tests
Tests for authentication, leads, outreach, emails, templates, content, PDFs, and analytics endpoints
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@nextcore.com"
ADMIN_PASSWORD = "admin123"


class TestHealthAndRoot:
    """Basic API health checks"""
    
    def test_api_root(self):
        """Test API root endpoint"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert data["message"] == "Nextcore Agent API"
        print("✓ API root endpoint working")


class TestAuthentication:
    """Authentication endpoint tests"""
    
    def test_login_success(self):
        """Test login with valid admin credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "email" in data
        assert data["email"] == ADMIN_EMAIL
        assert "name" in data
        assert "role" in data
        print(f"✓ Login successful for {ADMIN_EMAIL}")
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        print("✓ Invalid login correctly rejected")
    
    def test_register_new_user(self):
        """Test user registration"""
        unique_email = f"test_{uuid.uuid4().hex[:8]}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "name": "Test User",
            "email": unique_email,
            "password": "testpass123"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["email"] == unique_email.lower()
        print(f"✓ Registration successful for {unique_email}")
    
    def test_register_duplicate_email(self):
        """Test registration with existing email"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "name": "Duplicate User",
            "email": ADMIN_EMAIL,
            "password": "testpass123"
        })
        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        print("✓ Duplicate email registration correctly rejected")
    
    def test_get_me_authenticated(self):
        """Test /auth/me with valid token"""
        # First login
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        token = login_resp.json()["access_token"]
        
        # Get user info
        response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == ADMIN_EMAIL
        print("✓ /auth/me returns correct user data")
    
    def test_get_me_unauthenticated(self):
        """Test /auth/me without token"""
        response = requests.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 401
        print("✓ /auth/me correctly rejects unauthenticated requests")
    
    def test_logout(self):
        """Test logout endpoint"""
        response = requests.post(f"{BASE_URL}/api/auth/logout")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print("✓ Logout endpoint working")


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


class TestLeads:
    """Leads CRUD endpoint tests"""
    
    def test_get_leads(self, auth_headers):
        """Test GET /leads returns lead list"""
        response = requests.get(f"{BASE_URL}/api/leads", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0  # Should have seeded leads
        # Verify lead structure
        lead = data[0]
        assert "id" in lead
        assert "name" in lead
        assert "email" in lead
        assert "company" in lead
        assert "status" in lead
        assert "score" in lead
        print(f"✓ GET /leads returned {len(data)} leads")
    
    def test_get_leads_with_search(self, auth_headers):
        """Test GET /leads with search parameter"""
        response = requests.get(f"{BASE_URL}/api/leads?search=Sarah", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Should find Sarah Chen
        if len(data) > 0:
            assert any("sarah" in lead["name"].lower() for lead in data)
        print(f"✓ GET /leads with search returned {len(data)} results")
    
    def test_get_leads_with_status_filter(self, auth_headers):
        """Test GET /leads with status filter"""
        response = requests.get(f"{BASE_URL}/api/leads?status=new", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        for lead in data:
            assert lead["status"] == "new"
        print(f"✓ GET /leads with status filter returned {len(data)} leads")
    
    def test_create_lead(self, auth_headers):
        """Test POST /leads creates new lead"""
        new_lead = {
            "name": f"TEST_Lead_{uuid.uuid4().hex[:6]}",
            "email": f"test_{uuid.uuid4().hex[:6]}@testcorp.com",
            "company": "TestCorp",
            "industry": "Software B2B",
            "phone": "+1-555-9999"
        }
        response = requests.post(f"{BASE_URL}/api/leads", json=new_lead, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == new_lead["name"]
        assert data["email"] == new_lead["email"]
        assert data["company"] == new_lead["company"]
        assert "id" in data
        assert data["status"] == "new"
        print(f"✓ Created lead: {data['name']}")
        
        # Verify persistence with GET
        get_response = requests.get(f"{BASE_URL}/api/leads/{data['id']}", headers=auth_headers)
        assert get_response.status_code == 200
        fetched = get_response.json()
        assert fetched["name"] == new_lead["name"]
        print("✓ Lead persisted and retrievable")
    
    def test_update_lead_status(self, auth_headers):
        """Test PUT /leads/{id}/status updates lead status"""
        # Get a lead first
        leads_resp = requests.get(f"{BASE_URL}/api/leads", headers=auth_headers)
        leads = leads_resp.json()
        lead = leads[0]
        
        # Update status
        response = requests.put(
            f"{BASE_URL}/api/leads/{lead['id']}/status",
            json={"status": "contacted"},
            headers=auth_headers
        )
        assert response.status_code == 200
        print(f"✓ Updated lead {lead['id']} status")
    
    def test_get_leads_unauthenticated(self):
        """Test GET /leads without auth"""
        response = requests.get(f"{BASE_URL}/api/leads")
        assert response.status_code == 401
        print("✓ GET /leads correctly rejects unauthenticated requests")


class TestOutreach:
    """Outreach endpoint tests"""
    
    def test_get_outreach(self, auth_headers):
        """Test GET /outreach returns outreach list"""
        response = requests.get(f"{BASE_URL}/api/outreach", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0  # Should have seeded outreach
        # Verify structure
        item = data[0]
        assert "id" in item
        assert "channel" in item
        assert "message" in item
        assert "status" in item
        print(f"✓ GET /outreach returned {len(data)} items")
    
    def test_get_outreach_with_channel_filter(self, auth_headers):
        """Test GET /outreach with channel filter"""
        response = requests.get(f"{BASE_URL}/api/outreach?channel=email", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        for item in data:
            assert item["channel"] == "email"
        print(f"✓ GET /outreach with channel filter returned {len(data)} items")
    
    def test_create_outreach(self, auth_headers):
        """Test POST /outreach creates new outreach"""
        # Get a lead first
        leads_resp = requests.get(f"{BASE_URL}/api/leads", headers=auth_headers)
        lead = leads_resp.json()[0]
        
        new_outreach = {
            "lead_id": lead["id"],
            "channel": "email",
            "message": "Test outreach message",
            "subject": "Test Subject"
        }
        response = requests.post(f"{BASE_URL}/api/outreach", json=new_outreach, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["channel"] == "email"
        assert data["message"] == new_outreach["message"]
        assert "id" in data
        print(f"✓ Created outreach: {data['id']}")


class TestEmails:
    """Email tracking endpoint tests"""
    
    def test_get_emails(self, auth_headers):
        """Test GET /emails returns email list"""
        response = requests.get(f"{BASE_URL}/api/emails", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        if len(data) > 0:
            email = data[0]
            assert "id" in email
            assert "subject" in email
            assert "status" in email
            assert "opens" in email
            assert "clicks" in email
        print(f"✓ GET /emails returned {len(data)} emails")
    
    def test_simulate_email_open(self, auth_headers):
        """Test POST /emails/{id}/simulate/open"""
        # Get an email first
        emails_resp = requests.get(f"{BASE_URL}/api/emails", headers=auth_headers)
        emails = emails_resp.json()
        if len(emails) == 0:
            pytest.skip("No emails to test")
        
        # Find an email that can be opened (sent or delivered status)
        email = None
        for e in emails:
            if e["status"] in ["sent", "delivered"]:
                email = e
                break
        
        if not email:
            pytest.skip("No emails in sent/delivered status")
        
        response = requests.post(
            f"{BASE_URL}/api/emails/{email['id']}/simulate/open",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ Simulated email open for {email['id']}")


class TestTemplates:
    """Email templates endpoint tests"""
    
    def test_get_templates(self, auth_headers):
        """Test GET /email-templates returns template list"""
        response = requests.get(f"{BASE_URL}/api/email-templates", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0  # Should have seeded templates
        template = data[0]
        assert "id" in template
        assert "name" in template
        assert "subject" in template
        assert "blocks" in template
        print(f"✓ GET /email-templates returned {len(data)} templates")
    
    def test_create_template(self, auth_headers):
        """Test POST /email-templates creates new template"""
        new_template = {
            "name": f"TEST_Template_{uuid.uuid4().hex[:6]}",
            "subject": "Test Subject {{name}}",
            "blocks": [
                {"type": "header", "text": "Welcome"},
                {"type": "text", "content": "Hello {{name}}"}
            ],
            "industry": "Software B2B"
        }
        response = requests.post(f"{BASE_URL}/api/email-templates", json=new_template, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == new_template["name"]
        assert data["subject"] == new_template["subject"]
        assert len(data["blocks"]) == 2
        print(f"✓ Created template: {data['name']}")


class TestContent:
    """Content Studio endpoint tests"""
    
    def test_get_content(self, auth_headers):
        """Test GET /content returns content list"""
        response = requests.get(f"{BASE_URL}/api/content", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        if len(data) > 0:
            content = data[0]
            assert "id" in content
            assert "type" in content
            assert "content" in content
            assert "status" in content
        print(f"✓ GET /content returned {len(data)} items")
    
    def test_generate_content(self, auth_headers):
        """Test POST /content/generate creates new content"""
        new_content = {
            "type": "post",
            "prompt": "Write a short LinkedIn post about AI",
            "industry": "Software B2B"
        }
        response = requests.post(f"{BASE_URL}/api/content/generate", json=new_content, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["type"] == "post"
        assert data["prompt"] == new_content["prompt"]
        assert "content" in data
        assert len(data["content"]) > 0
        print(f"✓ Generated content: {data['id']}")


class TestPdfs:
    """PDF Tools endpoint tests"""
    
    def test_get_pdfs(self, auth_headers):
        """Test GET /pdfs returns PDF list"""
        response = requests.get(f"{BASE_URL}/api/pdfs", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        if len(data) > 0:
            pdf = data[0]
            assert "id" in pdf
            assert "name" in pdf
            assert "type" in pdf
            assert "status" in pdf
        print(f"✓ GET /pdfs returned {len(data)} PDFs")
    
    def test_generate_pdf(self, auth_headers):
        """Test POST /pdfs/generate creates new PDF"""
        new_pdf = {
            "name": f"TEST_Report_{uuid.uuid4().hex[:6]}",
            "type": "report",
            "company": "TestCorp",
            "industry": "Software B2B",
            "tags": ["test", "report"]
        }
        response = requests.post(f"{BASE_URL}/api/pdfs/generate", json=new_pdf, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == new_pdf["name"]
        assert data["type"] == "report"
        assert data["status"] == "ready"
        print(f"✓ Generated PDF: {data['name']}")


class TestAnalytics:
    """Analytics endpoint tests"""
    
    def test_get_analytics_overview(self, auth_headers):
        """Test GET /analytics/overview returns analytics data"""
        response = requests.get(f"{BASE_URL}/api/analytics/overview", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "total_leads" in data
        assert "total_outreach" in data
        assert "conversion_rate" in data
        assert "engagement_rate" in data
        assert "channel_stats" in data
        assert "industry_stats" in data
        print(f"✓ GET /analytics/overview returned data with {data['total_leads']} leads")
    
    def test_get_analytics_trends(self, auth_headers):
        """Test GET /analytics/trends returns trend data"""
        response = requests.get(f"{BASE_URL}/api/analytics/trends", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 30  # 30 days of data
        trend = data[0]
        assert "date" in trend
        assert "leads" in trend
        assert "outreach" in trend
        assert "conversions" in trend
        print(f"✓ GET /analytics/trends returned {len(data)} days of data")
    
    def test_get_analytics_predictions(self, auth_headers):
        """Test GET /analytics/predictions returns prediction data"""
        response = requests.get(f"{BASE_URL}/api/analytics/predictions", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 6  # 6 months of predictions
        prediction = data[0]
        assert "month" in prediction
        assert "predicted_conversion" in prediction
        assert "predicted_leads" in prediction
        assert "confidence" in prediction
        print(f"✓ GET /analytics/predictions returned {len(data)} months of predictions")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
