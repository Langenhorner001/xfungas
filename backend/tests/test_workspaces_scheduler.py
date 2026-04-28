"""
Test suite for Iteration 5: Workspaces (Multi-Tenant) and Campaign Scheduler features
Tests workspace CRUD, invite, switch, member management, and scheduler status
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


class TestAuthSetup:
    """Verify authentication works before testing workspaces"""
    
    def test_admin_login(self):
        """Test admin can login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["role"] == "admin"
        print(f"✓ Admin login successful: {data['email']}")
    
    def test_manager_login(self):
        """Test manager can login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": MANAGER_EMAIL,
            "password": MANAGER_PASSWORD
        })
        assert response.status_code == 200, f"Manager login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["role"] == "manager"
        print(f"✓ Manager login successful: {data['email']}")


class TestWorkspaceCRUD:
    """Test workspace CRUD operations"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin and get token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        self.token = response.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.admin_id = response.json().get("_id")
    
    def test_list_workspaces(self):
        """GET /api/workspaces - List workspaces where user is member"""
        response = requests.get(f"{BASE_URL}/api/workspaces", headers=self.headers)
        assert response.status_code == 200, f"List workspaces failed: {response.text}"
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Listed {len(data)} workspaces")
        # Should have at least the default workspace
        if len(data) > 0:
            ws = data[0]
            assert "id" in ws
            assert "name" in ws
            assert "members" in ws
            print(f"  - Default workspace: {ws['name']} with {len(ws.get('members', []))} members")
    
    def test_create_workspace(self):
        """POST /api/workspaces - Create workspace with owner as first member"""
        response = requests.post(f"{BASE_URL}/api/workspaces", headers=self.headers, json={
            "name": "TEST_Workspace_Create",
            "description": "Test workspace for iteration 5"
        })
        assert response.status_code == 200, f"Create workspace failed: {response.text}"
        data = response.json()
        assert data["name"] == "TEST_Workspace_Create"
        assert data["description"] == "Test workspace for iteration 5"
        assert data["owner_id"] == self.admin_id
        assert len(data["members"]) == 1
        assert data["members"][0]["role"] == "owner"
        print(f"✓ Created workspace: {data['name']} (id: {data['id']})")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/workspaces/{data['id']}", headers=self.headers)
    
    def test_get_workspace_with_stats(self):
        """GET /api/workspaces/:id - Returns workspace with live stats"""
        # First create a workspace
        create_resp = requests.post(f"{BASE_URL}/api/workspaces", headers=self.headers, json={
            "name": "TEST_Workspace_Stats",
            "description": "Test stats"
        })
        ws_id = create_resp.json()["id"]
        
        # Get workspace details
        response = requests.get(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers)
        assert response.status_code == 200, f"Get workspace failed: {response.text}"
        data = response.json()
        assert "stats" in data
        assert "leads" in data["stats"]
        assert "campaigns" in data["stats"]
        assert "outreach" in data["stats"]
        assert "members" in data["stats"]
        print(f"✓ Got workspace with stats: leads={data['stats']['leads']}, campaigns={data['stats']['campaigns']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers)
    
    def test_update_workspace(self):
        """PUT /api/workspaces/:id - Update workspace name/description"""
        # Create workspace
        create_resp = requests.post(f"{BASE_URL}/api/workspaces", headers=self.headers, json={
            "name": "TEST_Workspace_Update",
            "description": "Original description"
        })
        ws_id = create_resp.json()["id"]
        
        # Update
        response = requests.put(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers, json={
            "name": "TEST_Workspace_Updated",
            "description": "Updated description"
        })
        assert response.status_code == 200, f"Update workspace failed: {response.text}"
        
        # Verify
        get_resp = requests.get(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers)
        data = get_resp.json()
        assert data["name"] == "TEST_Workspace_Updated"
        assert data["description"] == "Updated description"
        print(f"✓ Updated workspace: {data['name']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers)
    
    def test_delete_workspace(self):
        """DELETE /api/workspaces/:id - Delete workspace (owner only)"""
        # Create workspace
        create_resp = requests.post(f"{BASE_URL}/api/workspaces", headers=self.headers, json={
            "name": "TEST_Workspace_Delete",
            "description": "To be deleted"
        })
        ws_id = create_resp.json()["id"]
        
        # Delete
        response = requests.delete(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers)
        assert response.status_code == 200, f"Delete workspace failed: {response.text}"
        
        # Verify deleted
        get_resp = requests.get(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers)
        assert get_resp.status_code == 404
        print(f"✓ Deleted workspace: {ws_id}")


class TestWorkspaceInvite:
    """Test workspace invite functionality"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin and create test workspace"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        self.admin_token = response.json().get("access_token")
        self.admin_headers = {"Authorization": f"Bearer {self.admin_token}"}
        self.admin_id = response.json().get("_id")
        
        # Login as manager
        mgr_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": MANAGER_EMAIL,
            "password": MANAGER_PASSWORD
        })
        self.manager_token = mgr_resp.json().get("access_token")
        self.manager_headers = {"Authorization": f"Bearer {self.manager_token}"}
        self.manager_id = mgr_resp.json().get("_id")
    
    def test_invite_registered_user(self):
        """POST /api/workspaces/:id/invite - Add registered user to workspace"""
        # Create workspace
        create_resp = requests.post(f"{BASE_URL}/api/workspaces", headers=self.admin_headers, json={
            "name": "TEST_Workspace_Invite",
            "description": "Test invite"
        })
        ws_id = create_resp.json()["id"]
        
        # Invite manager
        response = requests.post(f"{BASE_URL}/api/workspaces/{ws_id}/invite", headers=self.admin_headers, json={
            "email": MANAGER_EMAIL,
            "role": "manager"
        })
        assert response.status_code == 200, f"Invite failed: {response.text}"
        
        # Verify member added
        get_resp = requests.get(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.admin_headers)
        data = get_resp.json()
        member_emails = [m["email"] for m in data["members"]]
        assert MANAGER_EMAIL in member_emails
        print(f"✓ Invited {MANAGER_EMAIL} to workspace")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.admin_headers)
    
    def test_non_owner_cannot_invite(self):
        """Non-owner cannot invite (403)"""
        # Create workspace as admin
        create_resp = requests.post(f"{BASE_URL}/api/workspaces", headers=self.admin_headers, json={
            "name": "TEST_Workspace_NoInvite",
            "description": "Test no invite"
        })
        ws_id = create_resp.json()["id"]
        
        # Try to invite as manager (not owner)
        response = requests.post(f"{BASE_URL}/api/workspaces/{ws_id}/invite", headers=self.manager_headers, json={
            "email": "test@test.com",
            "role": "user"
        })
        # Manager is not a member of this workspace, so should get 404 or 403
        assert response.status_code in [403, 404], f"Expected 403/404, got {response.status_code}: {response.text}"
        print(f"✓ Non-owner correctly denied invite permission")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.admin_headers)
    
    def test_cannot_invite_nonexistent_user(self):
        """Cannot invite non-existent user"""
        # Create workspace
        create_resp = requests.post(f"{BASE_URL}/api/workspaces", headers=self.admin_headers, json={
            "name": "TEST_Workspace_NoUser",
            "description": "Test no user"
        })
        ws_id = create_resp.json()["id"]
        
        # Try to invite non-existent user
        response = requests.post(f"{BASE_URL}/api/workspaces/{ws_id}/invite", headers=self.admin_headers, json={
            "email": "nonexistent_user_12345@fake.com",
            "role": "user"
        })
        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
        print(f"✓ Cannot invite non-existent user (404)")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.admin_headers)


class TestWorkspaceSwitch:
    """Test workspace switching"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        self.token = response.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_switch_workspace(self):
        """POST /api/workspaces/:id/switch - Sets active workspace"""
        # Create workspace
        create_resp = requests.post(f"{BASE_URL}/api/workspaces", headers=self.headers, json={
            "name": "TEST_Workspace_Switch",
            "description": "Test switch"
        })
        ws_id = create_resp.json()["id"]
        
        # Switch to it
        response = requests.post(f"{BASE_URL}/api/workspaces/{ws_id}/switch", headers=self.headers)
        assert response.status_code == 200, f"Switch failed: {response.text}"
        data = response.json()
        assert data["workspace_id"] == ws_id
        print(f"✓ Switched to workspace: {ws_id}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers)


class TestWorkspaceMemberManagement:
    """Test workspace member management"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        self.token = response.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
        
        # Get manager ID
        mgr_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": MANAGER_EMAIL,
            "password": MANAGER_PASSWORD
        })
        self.manager_id = mgr_resp.json().get("_id")
    
    def test_change_member_role(self):
        """PUT /api/workspaces/:id/members/:memberId/role - Changes role"""
        # Create workspace and invite manager
        create_resp = requests.post(f"{BASE_URL}/api/workspaces", headers=self.headers, json={
            "name": "TEST_Workspace_Role",
            "description": "Test role change"
        })
        ws_id = create_resp.json()["id"]
        
        # Invite manager
        requests.post(f"{BASE_URL}/api/workspaces/{ws_id}/invite", headers=self.headers, json={
            "email": MANAGER_EMAIL,
            "role": "user"
        })
        
        # Change role
        response = requests.put(f"{BASE_URL}/api/workspaces/{ws_id}/members/{self.manager_id}/role", 
                               headers=self.headers, json={"role": "admin"})
        assert response.status_code == 200, f"Change role failed: {response.text}"
        
        # Verify
        get_resp = requests.get(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers)
        data = get_resp.json()
        mgr_member = next((m for m in data["members"] if m["email"] == MANAGER_EMAIL), None)
        assert mgr_member is not None
        assert mgr_member["role"] == "admin"
        print(f"✓ Changed member role to admin")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers)
    
    def test_remove_member(self):
        """DELETE /api/workspaces/:id/members/:memberId - Removes member"""
        # Create workspace and invite manager
        create_resp = requests.post(f"{BASE_URL}/api/workspaces", headers=self.headers, json={
            "name": "TEST_Workspace_Remove",
            "description": "Test remove member"
        })
        ws_id = create_resp.json()["id"]
        
        # Invite manager
        requests.post(f"{BASE_URL}/api/workspaces/{ws_id}/invite", headers=self.headers, json={
            "email": MANAGER_EMAIL,
            "role": "user"
        })
        
        # Remove member
        response = requests.delete(f"{BASE_URL}/api/workspaces/{ws_id}/members/{self.manager_id}", 
                                  headers=self.headers)
        assert response.status_code == 200, f"Remove member failed: {response.text}"
        
        # Verify
        get_resp = requests.get(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers)
        data = get_resp.json()
        member_emails = [m["email"] for m in data["members"]]
        assert MANAGER_EMAIL not in member_emails
        print(f"✓ Removed member from workspace")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/workspaces/{ws_id}", headers=self.headers)


class TestDefaultWorkspace:
    """Test default workspace seeding"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        self.token = response.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_default_workspace_exists(self):
        """Default workspace seeded with admin and manager as members"""
        response = requests.get(f"{BASE_URL}/api/workspaces", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        # Find default workspace
        default_ws = next((ws for ws in data if ws["name"] == "Default Workspace"), None)
        assert default_ws is not None, "Default workspace not found"
        
        # Check members
        member_emails = [m["email"] for m in default_ws.get("members", [])]
        assert ADMIN_EMAIL in member_emails, "Admin not in default workspace"
        assert MANAGER_EMAIL in member_emails, "Manager not in default workspace"
        
        # Check owner
        owner_member = next((m for m in default_ws["members"] if m["role"] == "owner"), None)
        assert owner_member is not None
        assert owner_member["email"] == ADMIN_EMAIL
        
        print(f"✓ Default workspace exists with {len(member_emails)} members: {member_emails}")


class TestCampaignScheduler:
    """Test campaign scheduler status"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        self.token = response.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_scheduler_status(self):
        """GET /api/scheduler/status - Returns running=true"""
        response = requests.get(f"{BASE_URL}/api/scheduler/status", headers=self.headers)
        assert response.status_code == 200, f"Scheduler status failed: {response.text}"
        data = response.json()
        
        assert "running" in data
        assert "pending_enrollments" in data
        assert "active_campaigns" in data
        
        # Scheduler should be running
        assert data["running"] == True, "Scheduler should be running"
        
        print(f"✓ Scheduler status: running={data['running']}, pending={data['pending_enrollments']}, active_campaigns={data['active_campaigns']}")


class TestExistingFeatures:
    """Verify existing features still work"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        self.token = response.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_dashboard_analytics(self):
        """GET /api/analytics/overview - Dashboard still works"""
        response = requests.get(f"{BASE_URL}/api/analytics/overview", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "total_leads" in data
        print(f"✓ Dashboard analytics working: {data['total_leads']} leads")
    
    def test_leads_list(self):
        """GET /api/leads - Leads still work"""
        response = requests.get(f"{BASE_URL}/api/leads", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Leads list working: {len(data)} leads")
    
    def test_campaigns_list(self):
        """GET /api/campaigns - Campaigns still work"""
        response = requests.get(f"{BASE_URL}/api/campaigns", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Campaigns list working: {len(data)} campaigns")
    
    def test_ab_tests_list(self):
        """GET /api/ab-tests - A/B tests still work"""
        response = requests.get(f"{BASE_URL}/api/ab-tests", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ A/B tests list working: {len(data)} tests")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
