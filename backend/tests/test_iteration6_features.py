"""
Iteration 6 Backend Tests
Features tested:
1. Activity Feed / Audit Log (GET /api/activity, GET /api/activity/stats)
2. Send Time Optimization (GET /api/send-time/analysis, GET /api/send-time/lead/:id)
3. Report Generation (POST /api/reports/generate - PDF export)
4. Activity Logging integration (lead creation, outreach sending)
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAuth:
    """Authentication tests - prerequisite for other tests"""
    
    @pytest.fixture(scope="class")
    def admin_session(self):
        """Get authenticated admin session"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@nextcore.com",
            "password": "admin123"
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        return session
    
    def test_admin_login(self, admin_session):
        """Verify admin can login"""
        response = admin_session.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "admin@nextcore.com"
        assert data["role"] == "admin"
        print(f"✓ Admin login successful: {data['email']}")


class TestActivityFeed:
    """Activity Feed / Audit Log tests"""
    
    @pytest.fixture(scope="class")
    def admin_session(self):
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@nextcore.com",
            "password": "admin123"
        })
        assert response.status_code == 200
        return session
    
    def test_get_activity_feed(self, admin_session):
        """GET /api/activity returns activity log entries"""
        response = admin_session.get(f"{BASE_URL}/api/activity")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Activity feed returned {len(data)} entries")
        # If there are entries, verify structure
        if len(data) > 0:
            entry = data[0]
            assert "id" in entry
            assert "user_email" in entry
            assert "action" in entry
            assert "entity_type" in entry
            assert "entity_name" in entry
            assert "timestamp" in entry
            print(f"  - Latest activity: {entry['action']} by {entry['user_email']}")
    
    def test_get_activity_feed_with_limit(self, admin_session):
        """GET /api/activity?limit=5 respects limit parameter"""
        response = admin_session.get(f"{BASE_URL}/api/activity?limit=5")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) <= 5
        print(f"✓ Activity feed with limit=5 returned {len(data)} entries")
    
    def test_get_activity_feed_with_filter(self, admin_session):
        """GET /api/activity?entity_type=lead filters by entity type"""
        response = admin_session.get(f"{BASE_URL}/api/activity?entity_type=lead")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # All entries should be of type 'lead'
        for entry in data:
            assert entry["entity_type"] == "lead"
        print(f"✓ Activity feed filtered by entity_type=lead returned {len(data)} entries")
    
    def test_get_activity_stats(self, admin_session):
        """GET /api/activity/stats returns statistics"""
        response = admin_session.get(f"{BASE_URL}/api/activity/stats")
        assert response.status_code == 200
        data = response.json()
        # Verify structure
        assert "total" in data
        assert "today" in data
        assert "this_week" in data
        assert "top_users" in data
        assert "action_breakdown" in data
        # Verify types
        assert isinstance(data["total"], int)
        assert isinstance(data["today"], int)
        assert isinstance(data["this_week"], int)
        assert isinstance(data["top_users"], list)
        assert isinstance(data["action_breakdown"], list)
        print(f"✓ Activity stats: total={data['total']}, today={data['today']}, this_week={data['this_week']}")
        if data["top_users"]:
            print(f"  - Top user: {data['top_users'][0]['email']} ({data['top_users'][0]['count']} actions)")


class TestSendTimeOptimization:
    """Send Time Optimization tests"""
    
    @pytest.fixture(scope="class")
    def admin_session(self):
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@nextcore.com",
            "password": "admin123"
        })
        assert response.status_code == 200
        return session
    
    def test_get_send_time_analysis(self, admin_session):
        """GET /api/send-time/analysis returns hourly and daily analysis"""
        response = admin_session.get(f"{BASE_URL}/api/send-time/analysis")
        assert response.status_code == 200
        data = response.json()
        # Verify structure
        assert "total_emails_analyzed" in data
        assert "hourly_data" in data
        assert "daily_data" in data
        assert "best_hours" in data
        assert "best_days" in data
        assert "recommendations" in data
        # Verify hourly_data structure (24 hours)
        assert len(data["hourly_data"]) == 24
        for hour_entry in data["hourly_data"]:
            assert "hour" in hour_entry
            assert "label" in hour_entry
            assert "sent" in hour_entry
            assert "engagement_score" in hour_entry
            assert "open_rate" in hour_entry
            assert "click_rate" in hour_entry
        # Verify daily_data structure (7 days)
        assert len(data["daily_data"]) == 7
        for day_entry in data["daily_data"]:
            assert "day" in day_entry
            assert "name" in day_entry
            assert "sent" in day_entry
            assert "open_rate" in day_entry
            assert "click_rate" in day_entry
        print(f"✓ Send time analysis: {data['total_emails_analyzed']} emails analyzed")
        if data["best_hours"]:
            print(f"  - Best hour: {data['best_hours'][0]['label']} (score: {data['best_hours'][0]['engagement_score']})")
        if data["recommendations"]:
            print(f"  - Recommendations: {data['recommendations'][0]}")
    
    def test_get_lead_send_time(self, admin_session):
        """GET /api/send-time/lead/:id returns personalized recommendation"""
        # First get a lead ID
        leads_response = admin_session.get(f"{BASE_URL}/api/leads?limit=1")
        assert leads_response.status_code == 200
        leads = leads_response.json()
        
        if len(leads) > 0:
            lead_id = leads[0]["id"]
            response = admin_session.get(f"{BASE_URL}/api/send-time/lead/{lead_id}")
            assert response.status_code == 200
            data = response.json()
            # Verify structure
            assert "recommendation" in data
            assert "best_hour" in data
            assert "best_day" in data
            print(f"✓ Lead send time for {leads[0]['name']}: {data['recommendation']}")
        else:
            # Test with non-existent lead
            response = admin_session.get(f"{BASE_URL}/api/send-time/lead/nonexistent-id")
            assert response.status_code == 200
            data = response.json()
            assert "recommendation" in data
            print(f"✓ Lead send time (no history): {data['recommendation']}")


class TestReportGeneration:
    """Report Generation / PDF Export tests"""
    
    @pytest.fixture(scope="class")
    def admin_session(self):
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@nextcore.com",
            "password": "admin123"
        })
        assert response.status_code == 200
        return session
    
    def test_generate_overview_report(self, admin_session):
        """POST /api/reports/generate creates PDF with overview data"""
        response = admin_session.post(f"{BASE_URL}/api/reports/generate", json={
            "type": "overview"
        })
        assert response.status_code == 200
        # Verify it's a PDF
        assert response.headers.get("content-type") == "application/pdf"
        # Verify content-disposition header
        content_disp = response.headers.get("content-disposition", "")
        assert "attachment" in content_disp
        assert "filename=" in content_disp
        # Verify PDF content (starts with %PDF)
        assert response.content[:4] == b'%PDF'
        print(f"✓ Overview report generated: {len(response.content)} bytes")
    
    def test_generate_leads_report(self, admin_session):
        """POST /api/reports/generate with type=leads creates PDF"""
        response = admin_session.post(f"{BASE_URL}/api/reports/generate", json={
            "type": "leads"
        })
        assert response.status_code == 200
        assert response.headers.get("content-type") == "application/pdf"
        assert response.content[:4] == b'%PDF'
        print(f"✓ Leads report generated: {len(response.content)} bytes")
    
    def test_generate_campaigns_report(self, admin_session):
        """POST /api/reports/generate with type=campaigns creates PDF"""
        response = admin_session.post(f"{BASE_URL}/api/reports/generate", json={
            "type": "campaigns"
        })
        assert response.status_code == 200
        assert response.headers.get("content-type") == "application/pdf"
        assert response.content[:4] == b'%PDF'
        print(f"✓ Campaigns report generated: {len(response.content)} bytes")


class TestActivityLogging:
    """Test that actions properly log to activity feed"""
    
    @pytest.fixture(scope="class")
    def admin_session(self):
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@nextcore.com",
            "password": "admin123"
        })
        assert response.status_code == 200
        return session
    
    def test_lead_creation_logs_activity(self, admin_session):
        """Creating a lead should log 'created_lead' activity"""
        # Get activity count before
        before_response = admin_session.get(f"{BASE_URL}/api/activity/stats")
        before_total = before_response.json()["total"]
        
        # Create a test lead
        lead_response = admin_session.post(f"{BASE_URL}/api/leads", json={
            "name": "TEST_ActivityLog_Lead",
            "email": "test_activity@example.com",
            "company": "Test Company",
            "industry": "Technology"
        })
        assert lead_response.status_code == 200
        lead_data = lead_response.json()
        lead_id = lead_data["id"]
        
        # Check activity was logged
        time.sleep(0.5)  # Small delay for async logging
        after_response = admin_session.get(f"{BASE_URL}/api/activity/stats")
        after_total = after_response.json()["total"]
        
        # Verify activity count increased
        assert after_total > before_total, "Activity count should increase after lead creation"
        
        # Verify the activity entry exists
        activity_response = admin_session.get(f"{BASE_URL}/api/activity?limit=5")
        activities = activity_response.json()
        found = False
        for act in activities:
            if act["action"] == "created_lead" and "TEST_ActivityLog_Lead" in act["entity_name"]:
                found = True
                assert act["entity_type"] == "lead"
                assert "admin@nextcore.com" in act["user_email"]
                break
        
        assert found, "created_lead activity should be logged"
        print(f"✓ Lead creation logged activity (total: {before_total} -> {after_total})")
        
        # Cleanup
        admin_session.delete(f"{BASE_URL}/api/leads/{lead_id}")
    
    def test_outreach_logs_activity(self, admin_session):
        """Sending outreach should log 'sent_outreach' activity"""
        # Get a lead to send outreach to
        leads_response = admin_session.get(f"{BASE_URL}/api/leads?limit=1")
        leads = leads_response.json()
        
        if len(leads) == 0:
            pytest.skip("No leads available for outreach test")
        
        lead_id = leads[0]["id"]
        lead_name = leads[0]["name"]
        
        # Get activity count before
        before_response = admin_session.get(f"{BASE_URL}/api/activity/stats")
        before_total = before_response.json()["total"]
        
        # Send outreach
        outreach_response = admin_session.post(f"{BASE_URL}/api/outreach", json={
            "lead_id": lead_id,
            "channel": "email",
            "message": "Test outreach message for activity logging",
            "subject": "Test Subject"
        })
        assert outreach_response.status_code == 200
        
        # Check activity was logged
        time.sleep(0.5)
        after_response = admin_session.get(f"{BASE_URL}/api/activity/stats")
        after_total = after_response.json()["total"]
        
        assert after_total > before_total, "Activity count should increase after outreach"
        
        # Verify the activity entry
        activity_response = admin_session.get(f"{BASE_URL}/api/activity?limit=5")
        activities = activity_response.json()
        found = False
        for act in activities:
            if act["action"] == "sent_outreach" and lead_name in act["entity_name"]:
                found = True
                assert act["entity_type"] == "outreach"
                break
        
        assert found, "sent_outreach activity should be logged"
        print(f"✓ Outreach logged activity (total: {before_total} -> {after_total})")
    
    def test_report_generation_logs_activity(self, admin_session):
        """Generating a report should log 'generated_report' activity"""
        # Get activity count before
        before_response = admin_session.get(f"{BASE_URL}/api/activity/stats")
        before_total = before_response.json()["total"]
        
        # Generate report
        report_response = admin_session.post(f"{BASE_URL}/api/reports/generate", json={
            "type": "overview"
        })
        assert report_response.status_code == 200
        
        # Check activity was logged
        time.sleep(0.5)
        after_response = admin_session.get(f"{BASE_URL}/api/activity/stats")
        after_total = after_response.json()["total"]
        
        assert after_total > before_total, "Activity count should increase after report generation"
        
        # Verify the activity entry
        activity_response = admin_session.get(f"{BASE_URL}/api/activity?limit=5")
        activities = activity_response.json()
        found = False
        for act in activities:
            if act["action"] == "generated_report":
                found = True
                assert act["entity_type"] == "report"
                break
        
        assert found, "generated_report activity should be logged"
        print(f"✓ Report generation logged activity (total: {before_total} -> {after_total})")


class TestExistingFeatures:
    """Verify existing features still work"""
    
    @pytest.fixture(scope="class")
    def admin_session(self):
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@nextcore.com",
            "password": "admin123"
        })
        assert response.status_code == 200
        return session
    
    def test_dashboard_analytics(self, admin_session):
        """GET /api/analytics/overview still works"""
        response = admin_session.get(f"{BASE_URL}/api/analytics/overview")
        assert response.status_code == 200
        data = response.json()
        assert "total_leads" in data
        assert "conversion_rate" in data
        print(f"✓ Dashboard analytics: {data['total_leads']} leads, {data['conversion_rate']}% conversion")
    
    def test_leads_list(self, admin_session):
        """GET /api/leads still works"""
        response = admin_session.get(f"{BASE_URL}/api/leads")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Leads list: {len(data)} leads")
    
    def test_campaigns_list(self, admin_session):
        """GET /api/campaigns still works"""
        response = admin_session.get(f"{BASE_URL}/api/campaigns")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Campaigns list: {len(data)} campaigns")
    
    def test_workspaces_list(self, admin_session):
        """GET /api/workspaces still works"""
        response = admin_session.get(f"{BASE_URL}/api/workspaces")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Workspaces list: {len(data)} workspaces")
    
    def test_emails_list(self, admin_session):
        """GET /api/emails still works"""
        response = admin_session.get(f"{BASE_URL}/api/emails")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Emails list: {len(data)} emails")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
