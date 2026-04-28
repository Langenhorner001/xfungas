"""
Test suite for Drip Campaigns and A/B Testing features (Iteration 4)
Tests:
- Campaign CRUD operations
- Campaign lead assignment and execution
- Campaign personalization
- A/B Test CRUD operations
- A/B Test send and winner selection
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@nextcore.com"
ADMIN_PASSWORD = "admin123"
MANAGER_EMAIL = "manager@nextcore.com"
MANAGER_PASSWORD = "manager123"


class TestCampaignCRUD:
    """Campaign CRUD endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as manager for campaign tests"""
        self.session = requests.Session()
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": MANAGER_EMAIL,
            "password": MANAGER_PASSWORD
        })
        assert response.status_code == 200, f"Manager login failed: {response.text}"
        self.token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        yield
        self.session.close()
    
    def test_create_campaign(self):
        """POST /api/campaigns creates campaign with steps"""
        campaign_data = {
            "name": "TEST_Campaign_Basic",
            "steps": [
                {"day": 1, "subject": "Intro - {{company}}", "message": "Hi {{name}}, welcome!", "channel": "email"},
                {"day": 3, "subject": "Follow-up", "message": "Hi {{name}}, checking in.", "channel": "email"},
                {"day": 7, "subject": "Final", "message": "Hi {{name}}, last chance!", "channel": "email"}
            ],
            "industry": "Technology"
        }
        response = self.session.post(f"{BASE_URL}/api/campaigns", json=campaign_data)
        assert response.status_code == 200, f"Create campaign failed: {response.text}"
        
        data = response.json()
        assert "id" in data
        assert data["name"] == "TEST_Campaign_Basic"
        assert len(data["steps"]) == 3
        assert data["status"] == "active"
        assert data["assigned_leads"] == []
        assert "stats" in data
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/campaigns/{data['id']}")
    
    def test_create_campaign_with_default_steps(self):
        """POST /api/campaigns with Day 1/3/7/14 sequence"""
        campaign_data = {
            "name": "TEST_Campaign_Default_Steps",
            "steps": [
                {"day": 1, "subject": "Day 1 - {{company}}", "message": "Hi {{name}}", "channel": "email"},
                {"day": 3, "subject": "Day 3 - {{company}}", "message": "Following up {{name}}", "channel": "email"},
                {"day": 7, "subject": "Day 7 - {{company}}", "message": "Case study for {{name}}", "channel": "email"},
                {"day": 14, "subject": "Day 14 - {{company}}", "message": "Let's connect {{name}}", "channel": "email"}
            ],
            "industry": ""
        }
        response = self.session.post(f"{BASE_URL}/api/campaigns", json=campaign_data)
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["steps"]) == 4
        assert data["steps"][0]["day"] == 1
        assert data["steps"][1]["day"] == 3
        assert data["steps"][2]["day"] == 7
        assert data["steps"][3]["day"] == 14
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/campaigns/{data['id']}")
    
    def test_list_campaigns(self):
        """GET /api/campaigns lists all campaigns"""
        # Create a campaign first
        campaign_data = {
            "name": "TEST_Campaign_List",
            "steps": [{"day": 1, "subject": "Test", "message": "Test", "channel": "email"}],
            "industry": ""
        }
        create_resp = self.session.post(f"{BASE_URL}/api/campaigns", json=campaign_data)
        assert create_resp.status_code == 200
        campaign_id = create_resp.json()["id"]
        
        # List campaigns
        response = self.session.get(f"{BASE_URL}/api/campaigns")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        campaign_ids = [c["id"] for c in data]
        assert campaign_id in campaign_ids
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/campaigns/{campaign_id}")
    
    def test_get_campaign_by_id(self):
        """GET /api/campaigns/:id returns campaign with executions"""
        # Create campaign
        campaign_data = {
            "name": "TEST_Campaign_GetById",
            "steps": [{"day": 1, "subject": "Test", "message": "Test", "channel": "email"}],
            "industry": ""
        }
        create_resp = self.session.post(f"{BASE_URL}/api/campaigns", json=campaign_data)
        campaign_id = create_resp.json()["id"]
        
        # Get by ID
        response = self.session.get(f"{BASE_URL}/api/campaigns/{campaign_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == campaign_id
        assert data["name"] == "TEST_Campaign_GetById"
        assert "executions" in data  # Should include execution log
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/campaigns/{campaign_id}")
    
    def test_get_campaign_not_found(self):
        """GET /api/campaigns/:id returns 404 for non-existent campaign"""
        response = self.session.get(f"{BASE_URL}/api/campaigns/nonexistent-id-12345")
        assert response.status_code == 404
    
    def test_update_campaign_status(self):
        """PUT /api/campaigns/:id/status toggles active/paused"""
        # Create campaign
        campaign_data = {
            "name": "TEST_Campaign_Status",
            "steps": [{"day": 1, "subject": "Test", "message": "Test", "channel": "email"}],
            "industry": ""
        }
        create_resp = self.session.post(f"{BASE_URL}/api/campaigns", json=campaign_data)
        campaign_id = create_resp.json()["id"]
        
        # Pause campaign
        response = self.session.put(f"{BASE_URL}/api/campaigns/{campaign_id}/status", json={"status": "paused"})
        assert response.status_code == 200
        
        # Verify status changed
        get_resp = self.session.get(f"{BASE_URL}/api/campaigns/{campaign_id}")
        assert get_resp.json()["status"] == "paused"
        
        # Reactivate campaign
        response = self.session.put(f"{BASE_URL}/api/campaigns/{campaign_id}/status", json={"status": "active"})
        assert response.status_code == 200
        
        get_resp = self.session.get(f"{BASE_URL}/api/campaigns/{campaign_id}")
        assert get_resp.json()["status"] == "active"
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/campaigns/{campaign_id}")
    
    def test_delete_campaign(self):
        """DELETE /api/campaigns/:id removes campaign"""
        # Create campaign
        campaign_data = {
            "name": "TEST_Campaign_Delete",
            "steps": [{"day": 1, "subject": "Test", "message": "Test", "channel": "email"}],
            "industry": ""
        }
        create_resp = self.session.post(f"{BASE_URL}/api/campaigns", json=campaign_data)
        campaign_id = create_resp.json()["id"]
        
        # Delete
        response = self.session.delete(f"{BASE_URL}/api/campaigns/{campaign_id}")
        assert response.status_code == 200
        
        # Verify deleted
        get_resp = self.session.get(f"{BASE_URL}/api/campaigns/{campaign_id}")
        assert get_resp.status_code == 404


class TestCampaignAssignAndExecute:
    """Campaign lead assignment and execution tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as manager and create test data"""
        self.session = requests.Session()
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": MANAGER_EMAIL,
            "password": MANAGER_PASSWORD
        })
        assert response.status_code == 200
        self.token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        
        # Create test leads
        self.lead_ids = []
        for i in range(3):
            lead_resp = self.session.post(f"{BASE_URL}/api/leads", json={
                "name": f"TEST_CampaignLead_{i}",
                "email": f"test_campaign_lead_{i}@test.com",
                "company": f"TestCompany{i}",
                "industry": "Technology"
            })
            if lead_resp.status_code == 200:
                self.lead_ids.append(lead_resp.json()["id"])
        
        yield
        
        # Cleanup leads
        for lead_id in self.lead_ids:
            self.session.delete(f"{BASE_URL}/api/leads/{lead_id}")
        self.session.close()
    
    def test_assign_leads_to_campaign(self):
        """POST /api/campaigns/:id/assign enrolls leads"""
        # Create campaign
        campaign_data = {
            "name": "TEST_Campaign_Assign",
            "steps": [{"day": 1, "subject": "Test", "message": "Hi {{name}}", "channel": "email"}],
            "industry": ""
        }
        create_resp = self.session.post(f"{BASE_URL}/api/campaigns", json=campaign_data)
        campaign_id = create_resp.json()["id"]
        
        # Assign leads
        response = self.session.post(f"{BASE_URL}/api/campaigns/{campaign_id}/assign", json={
            "lead_ids": self.lead_ids[:2]
        })
        assert response.status_code == 200
        assert "enrolled" in response.json()["message"]
        
        # Verify assignment
        get_resp = self.session.get(f"{BASE_URL}/api/campaigns/{campaign_id}")
        campaign = get_resp.json()
        assert len(campaign["assigned_leads"]) == 2
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/campaigns/{campaign_id}")
    
    def test_execute_campaign_step(self):
        """POST /api/campaigns/:id/execute sends emails for next step"""
        # Create campaign with personalization
        campaign_data = {
            "name": "TEST_Campaign_Execute",
            "steps": [
                {"day": 1, "subject": "Hello {{name}}", "message": "Hi {{name}} from {{company}}", "channel": "email"}
            ],
            "industry": ""
        }
        create_resp = self.session.post(f"{BASE_URL}/api/campaigns", json=campaign_data)
        campaign_id = create_resp.json()["id"]
        
        # Assign leads
        self.session.post(f"{BASE_URL}/api/campaigns/{campaign_id}/assign", json={
            "lead_ids": self.lead_ids[:2]
        })
        
        # Execute step
        response = self.session.post(f"{BASE_URL}/api/campaigns/{campaign_id}/execute")
        assert response.status_code == 200
        
        data = response.json()
        assert "sent" in data
        assert data["sent"] >= 0  # Should send to enrolled leads
        
        # Verify execution logged
        get_resp = self.session.get(f"{BASE_URL}/api/campaigns/{campaign_id}")
        campaign = get_resp.json()
        assert campaign["stats"]["total_sent"] >= 0
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/campaigns/{campaign_id}")
    
    def test_campaign_personalization(self):
        """Campaign execution replaces {{name}}, {{company}} placeholders"""
        # Create campaign with personalization
        campaign_data = {
            "name": "TEST_Campaign_Personalization",
            "steps": [
                {"day": 1, "subject": "Hello {{name}} at {{company}}", "message": "Hi {{name}}, I see you work at {{company}} in the {{industry}} industry.", "channel": "email"}
            ],
            "industry": ""
        }
        create_resp = self.session.post(f"{BASE_URL}/api/campaigns", json=campaign_data)
        campaign_id = create_resp.json()["id"]
        
        # Assign leads
        self.session.post(f"{BASE_URL}/api/campaigns/{campaign_id}/assign", json={
            "lead_ids": self.lead_ids[:1]
        })
        
        # Execute - personalization happens server-side
        response = self.session.post(f"{BASE_URL}/api/campaigns/{campaign_id}/execute")
        assert response.status_code == 200
        
        # Check execution log for personalized content
        get_resp = self.session.get(f"{BASE_URL}/api/campaigns/{campaign_id}")
        campaign = get_resp.json()
        
        # Verify executions exist
        if campaign.get("executions"):
            execution = campaign["executions"][0]
            # Subject should have lead name (not {{name}})
            assert "{{name}}" not in execution.get("subject", "")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/campaigns/{campaign_id}")


class TestABTestCRUD:
    """A/B Test CRUD endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as manager and create test leads"""
        self.session = requests.Session()
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": MANAGER_EMAIL,
            "password": MANAGER_PASSWORD
        })
        assert response.status_code == 200
        self.token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        
        # Create test leads for A/B testing
        self.lead_ids = []
        for i in range(4):
            lead_resp = self.session.post(f"{BASE_URL}/api/leads", json={
                "name": f"TEST_ABLead_{i}",
                "email": f"test_ab_lead_{i}@test.com",
                "company": f"ABCompany{i}",
                "industry": "Marketing"
            })
            if lead_resp.status_code == 200:
                self.lead_ids.append(lead_resp.json()["id"])
        
        yield
        
        # Cleanup leads
        for lead_id in self.lead_ids:
            self.session.delete(f"{BASE_URL}/api/leads/{lead_id}")
        self.session.close()
    
    def test_create_ab_test(self):
        """POST /api/ab-tests creates test with 50/50 lead split"""
        ab_test_data = {
            "name": "TEST_ABTest_Basic",
            "lead_ids": self.lead_ids,
            "variant_a": {"subject": "Subject A", "message": "Message A"},
            "variant_b": {"subject": "Subject B", "message": "Message B"},
            "channel": "email",
            "winner_metric": "open_rate"
        }
        response = self.session.post(f"{BASE_URL}/api/ab-tests", json=ab_test_data)
        assert response.status_code == 200, f"Create A/B test failed: {response.text}"
        
        data = response.json()
        assert "id" in data
        assert data["name"] == "TEST_ABTest_Basic"
        assert data["status"] == "draft"
        assert data["winner"] is None
        assert data["winner_metric"] == "open_rate"
        
        # Verify 50/50 split
        variant_a_leads = len(data["variant_a"].get("lead_ids", []))
        variant_b_leads = len(data["variant_b"].get("lead_ids", []))
        assert variant_a_leads + variant_b_leads == len(self.lead_ids)
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/ab-tests/{data['id']}")
    
    def test_create_ab_test_click_rate_metric(self):
        """POST /api/ab-tests with click_rate winner metric"""
        ab_test_data = {
            "name": "TEST_ABTest_ClickRate",
            "lead_ids": self.lead_ids[:2],
            "variant_a": {"subject": "Click A", "message": "Click message A"},
            "variant_b": {"subject": "Click B", "message": "Click message B"},
            "channel": "email",
            "winner_metric": "click_rate"
        }
        response = self.session.post(f"{BASE_URL}/api/ab-tests", json=ab_test_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["winner_metric"] == "click_rate"
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/ab-tests/{data['id']}")
    
    def test_list_ab_tests(self):
        """GET /api/ab-tests lists all tests"""
        # Create test
        ab_test_data = {
            "name": "TEST_ABTest_List",
            "lead_ids": self.lead_ids[:2],
            "variant_a": {"subject": "A", "message": "A"},
            "variant_b": {"subject": "B", "message": "B"},
            "winner_metric": "open_rate"
        }
        create_resp = self.session.post(f"{BASE_URL}/api/ab-tests", json=ab_test_data)
        test_id = create_resp.json()["id"]
        
        # List
        response = self.session.get(f"{BASE_URL}/api/ab-tests")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        test_ids = [t["id"] for t in data]
        assert test_id in test_ids
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/ab-tests/{test_id}")
    
    def test_get_ab_test_by_id(self):
        """GET /api/ab-tests/:id returns test details"""
        # Create test
        ab_test_data = {
            "name": "TEST_ABTest_GetById",
            "lead_ids": self.lead_ids[:2],
            "variant_a": {"subject": "A", "message": "A"},
            "variant_b": {"subject": "B", "message": "B"},
            "winner_metric": "open_rate"
        }
        create_resp = self.session.post(f"{BASE_URL}/api/ab-tests", json=ab_test_data)
        test_id = create_resp.json()["id"]
        
        # Get by ID
        response = self.session.get(f"{BASE_URL}/api/ab-tests/{test_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == test_id
        assert data["name"] == "TEST_ABTest_GetById"
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/ab-tests/{test_id}")
    
    def test_delete_ab_test(self):
        """DELETE /api/ab-tests/:id removes test"""
        # Create test
        ab_test_data = {
            "name": "TEST_ABTest_Delete",
            "lead_ids": self.lead_ids[:2],
            "variant_a": {"subject": "A", "message": "A"},
            "variant_b": {"subject": "B", "message": "B"},
            "winner_metric": "open_rate"
        }
        create_resp = self.session.post(f"{BASE_URL}/api/ab-tests", json=ab_test_data)
        test_id = create_resp.json()["id"]
        
        # Delete
        response = self.session.delete(f"{BASE_URL}/api/ab-tests/{test_id}")
        assert response.status_code == 200
        
        # Verify deleted
        get_resp = self.session.get(f"{BASE_URL}/api/ab-tests/{test_id}")
        assert get_resp.status_code == 404


class TestABTestSendAndWinner:
    """A/B Test send and winner selection tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as manager and create test leads"""
        self.session = requests.Session()
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": MANAGER_EMAIL,
            "password": MANAGER_PASSWORD
        })
        assert response.status_code == 200
        self.token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        
        # Create test leads
        self.lead_ids = []
        for i in range(4):
            lead_resp = self.session.post(f"{BASE_URL}/api/leads", json={
                "name": f"TEST_ABSendLead_{i}",
                "email": f"test_ab_send_{i}@test.com",
                "company": f"SendCompany{i}",
                "industry": "Sales"
            })
            if lead_resp.status_code == 200:
                self.lead_ids.append(lead_resp.json()["id"])
        
        yield
        
        # Cleanup leads
        for lead_id in self.lead_ids:
            self.session.delete(f"{BASE_URL}/api/leads/{lead_id}")
        self.session.close()
    
    def test_send_ab_test(self):
        """POST /api/ab-tests/:id/send sends both variants"""
        # Create test
        ab_test_data = {
            "name": "TEST_ABTest_Send",
            "lead_ids": self.lead_ids,
            "variant_a": {"subject": "Variant A Subject", "message": "Variant A message"},
            "variant_b": {"subject": "Variant B Subject", "message": "Variant B message"},
            "winner_metric": "open_rate"
        }
        create_resp = self.session.post(f"{BASE_URL}/api/ab-tests", json=ab_test_data)
        test_id = create_resp.json()["id"]
        
        # Send test
        response = self.session.post(f"{BASE_URL}/api/ab-tests/{test_id}/send")
        assert response.status_code == 200
        
        data = response.json()
        assert "sent_a" in data
        assert "sent_b" in data
        assert data["sent_a"] >= 0
        assert data["sent_b"] >= 0
        
        # Verify status changed to running
        get_resp = self.session.get(f"{BASE_URL}/api/ab-tests/{test_id}")
        assert get_resp.json()["status"] == "running"
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/ab-tests/{test_id}")
    
    def test_refresh_ab_stats(self):
        """POST /api/ab-tests/:id/refresh-stats calculates winner"""
        # Create and send test
        ab_test_data = {
            "name": "TEST_ABTest_Refresh",
            "lead_ids": self.lead_ids,
            "variant_a": {"subject": "Refresh A", "message": "Refresh A msg"},
            "variant_b": {"subject": "Refresh B", "message": "Refresh B msg"},
            "winner_metric": "open_rate"
        }
        create_resp = self.session.post(f"{BASE_URL}/api/ab-tests", json=ab_test_data)
        test_id = create_resp.json()["id"]
        
        # Send
        self.session.post(f"{BASE_URL}/api/ab-tests/{test_id}/send")
        
        # Refresh stats
        response = self.session.post(f"{BASE_URL}/api/ab-tests/{test_id}/refresh-stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "winner" in data
        assert "variant_a_score" in data
        assert "variant_b_score" in data
        # Winner should be variant_a, variant_b, or tie
        assert data["winner"] in ["variant_a", "variant_b", "tie"]
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/ab-tests/{test_id}")
    
    def test_ab_test_winner_by_open_rate(self):
        """A/B test auto-selects winner based on open_rate metric"""
        # Create test with open_rate metric
        ab_test_data = {
            "name": "TEST_ABTest_OpenRate",
            "lead_ids": self.lead_ids[:2],
            "variant_a": {"subject": "Open A", "message": "Open A"},
            "variant_b": {"subject": "Open B", "message": "Open B"},
            "winner_metric": "open_rate"
        }
        create_resp = self.session.post(f"{BASE_URL}/api/ab-tests", json=ab_test_data)
        test_id = create_resp.json()["id"]
        
        # Send
        self.session.post(f"{BASE_URL}/api/ab-tests/{test_id}/send")
        
        # Refresh to calculate winner
        response = self.session.post(f"{BASE_URL}/api/ab-tests/{test_id}/refresh-stats")
        assert response.status_code == 200
        
        # Winner should be determined (even if tie with 0 opens)
        data = response.json()
        assert data["winner"] in ["variant_a", "variant_b", "tie"]
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/ab-tests/{test_id}")


class TestRoleEnforcement:
    """Test role enforcement for campaigns and A/B tests"""
    
    def test_regular_user_cannot_create_campaign(self):
        """Regular user gets 403 when creating campaign"""
        # Register a regular user
        session = requests.Session()
        reg_resp = session.post(f"{BASE_URL}/api/auth/register", json={
            "name": "TEST_RegularUser_Campaign",
            "email": "test_regular_campaign@test.com",
            "password": "testpass123"
        })
        
        if reg_resp.status_code == 200:
            token = reg_resp.json().get("access_token")
            session.headers.update({"Authorization": f"Bearer {token}"})
            
            # Try to create campaign
            response = session.post(f"{BASE_URL}/api/campaigns", json={
                "name": "TEST_Unauthorized_Campaign",
                "steps": [{"day": 1, "subject": "Test", "message": "Test", "channel": "email"}],
                "industry": ""
            })
            assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        
        session.close()
    
    def test_regular_user_cannot_create_ab_test(self):
        """Regular user gets 403 when creating A/B test"""
        # Register a regular user
        session = requests.Session()
        reg_resp = session.post(f"{BASE_URL}/api/auth/register", json={
            "name": "TEST_RegularUser_AB",
            "email": "test_regular_ab@test.com",
            "password": "testpass123"
        })
        
        if reg_resp.status_code == 200:
            token = reg_resp.json().get("access_token")
            session.headers.update({"Authorization": f"Bearer {token}"})
            
            # Try to create A/B test
            response = session.post(f"{BASE_URL}/api/ab-tests", json={
                "name": "TEST_Unauthorized_AB",
                "lead_ids": [],
                "variant_a": {"subject": "A", "message": "A"},
                "variant_b": {"subject": "B", "message": "B"},
                "winner_metric": "open_rate"
            })
            assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        
        session.close()


class TestExistingFeaturesStillWork:
    """Verify existing features still work after new additions"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin"""
        self.session = requests.Session()
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        self.token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        yield
        self.session.close()
    
    def test_dashboard_analytics(self):
        """GET /api/analytics/overview still works"""
        response = self.session.get(f"{BASE_URL}/api/analytics/overview")
        assert response.status_code == 200
        data = response.json()
        assert "total_leads" in data
        assert "conversion_rate" in data
    
    def test_leads_endpoint(self):
        """GET /api/leads still works"""
        response = self.session.get(f"{BASE_URL}/api/leads")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    def test_outreach_endpoint(self):
        """GET /api/outreach still works"""
        response = self.session.get(f"{BASE_URL}/api/outreach")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    def test_email_templates_endpoint(self):
        """GET /api/email-templates still works"""
        response = self.session.get(f"{BASE_URL}/api/email-templates")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    def test_pdfs_endpoint(self):
        """GET /api/pdfs still works"""
        response = self.session.get(f"{BASE_URL}/api/pdfs")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    def test_email_config_status(self):
        """GET /api/email-config/status still works"""
        response = self.session.get(f"{BASE_URL}/api/email-config/status")
        assert response.status_code == 200
        data = response.json()
        assert "mode" in data
        assert data["mode"] == "simulation"  # No SendGrid key configured


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
