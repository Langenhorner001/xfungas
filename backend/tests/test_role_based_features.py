"""
Nextcore Agent - Role-Based Features Tests (Iteration 3)
Tests for:
- Role-based access control (admin/manager/user)
- User management endpoints (admin only)
- Email configuration status
- Template editor with blocks
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@nextcore.com"
ADMIN_PASSWORD = "admin123"
MANAGER_EMAIL = "manager@nextcore.com"
MANAGER_PASSWORD = "manager123"


@pytest.fixture
def admin_token():
    """Get admin authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    if response.status_code == 200:
        return response.json()["access_token"]
    pytest.skip("Admin authentication failed")


@pytest.fixture
def admin_headers(admin_token):
    """Get headers with admin token"""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def manager_token():
    """Get manager authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": MANAGER_EMAIL,
        "password": MANAGER_PASSWORD
    })
    if response.status_code == 200:
        return response.json()["access_token"]
    pytest.skip("Manager authentication failed")


@pytest.fixture
def manager_headers(manager_token):
    """Get headers with manager token"""
    return {"Authorization": f"Bearer {manager_token}"}


@pytest.fixture
def regular_user_token(admin_headers):
    """Create and get a regular user token"""
    unique_id = uuid.uuid4().hex[:6]
    email = f"test_user_{unique_id}@test.com"
    password = "testpass123"
    
    # Register new user
    response = requests.post(f"{BASE_URL}/api/auth/register", json={
        "name": f"Test User {unique_id}",
        "email": email,
        "password": password
    })
    
    if response.status_code == 200:
        return response.json()["access_token"], email
    pytest.skip("Regular user registration failed")


@pytest.fixture
def regular_user_headers(regular_user_token):
    """Get headers with regular user token"""
    token, email = regular_user_token
    return {"Authorization": f"Bearer {token}"}, email


# ═══════════════════════════════════════════
# Admin User Management Tests
# ═══════════════════════════════════════════
class TestAdminUserManagement:
    """Tests for admin-only user management endpoints"""
    
    def test_admin_can_list_users(self, admin_headers):
        """Test GET /users - Admin can list all users"""
        response = requests.get(f"{BASE_URL}/api/users", headers=admin_headers)
        assert response.status_code == 200
        users = response.json()
        
        assert isinstance(users, list)
        assert len(users) >= 2, "Should have at least admin and manager users"
        
        # Verify user structure
        user = users[0]
        assert "_id" in user
        assert "email" in user
        assert "name" in user
        assert "role" in user
        assert "password_hash" not in user, "Password hash should not be exposed"
        
        # Verify admin and manager exist
        emails = [u["email"] for u in users]
        assert ADMIN_EMAIL in emails, "Admin user should exist"
        assert MANAGER_EMAIL in emails, "Manager user should exist"
        print(f"✓ Admin can list users: {len(users)} users found")
    
    def test_manager_cannot_list_users(self, manager_headers):
        """Test GET /users - Manager cannot access user list"""
        response = requests.get(f"{BASE_URL}/api/users", headers=manager_headers)
        assert response.status_code == 403
        assert "admin" in response.json().get("detail", "").lower()
        print("✓ Manager correctly denied access to user list (403)")
    
    def test_regular_user_cannot_list_users(self, regular_user_headers):
        """Test GET /users - Regular user cannot access user list"""
        headers, _ = regular_user_headers
        response = requests.get(f"{BASE_URL}/api/users", headers=headers)
        assert response.status_code == 403
        print("✓ Regular user correctly denied access to user list (403)")
    
    def test_admin_can_change_user_role(self, admin_headers):
        """Test PUT /users/:id/role - Admin can change user roles"""
        # First, create a test user
        unique_id = uuid.uuid4().hex[:6]
        reg_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "name": f"TEST_RoleChange_{unique_id}",
            "email": f"test_rolechange_{unique_id}@test.com",
            "password": "testpass123"
        })
        assert reg_response.status_code == 200
        
        # Get the user ID
        users = requests.get(f"{BASE_URL}/api/users", headers=admin_headers).json()
        test_user = next((u for u in users if f"test_rolechange_{unique_id}" in u["email"]), None)
        assert test_user is not None, "Test user should exist"
        
        # Change role to manager
        response = requests.put(
            f"{BASE_URL}/api/users/{test_user['_id']}/role",
            json={"role": "manager"},
            headers=admin_headers
        )
        assert response.status_code == 200
        assert "manager" in response.json().get("message", "").lower()
        
        # Verify role was changed
        users_after = requests.get(f"{BASE_URL}/api/users", headers=admin_headers).json()
        updated_user = next((u for u in users_after if u["_id"] == test_user["_id"]), None)
        assert updated_user["role"] == "manager", "Role should be updated to manager"
        print(f"✓ Admin changed user role to manager successfully")
    
    def test_admin_cannot_change_own_role(self, admin_headers):
        """Test PUT /users/:id/role - Admin cannot change their own role"""
        # Get admin user ID
        users = requests.get(f"{BASE_URL}/api/users", headers=admin_headers).json()
        admin_user = next((u for u in users if u["email"] == ADMIN_EMAIL), None)
        assert admin_user is not None
        
        response = requests.put(
            f"{BASE_URL}/api/users/{admin_user['_id']}/role",
            json={"role": "user"},
            headers=admin_headers
        )
        assert response.status_code == 400
        assert "own role" in response.json().get("detail", "").lower()
        print("✓ Admin correctly prevented from changing own role")
    
    def test_invalid_role_rejected(self, admin_headers):
        """Test PUT /users/:id/role - Invalid role is rejected"""
        users = requests.get(f"{BASE_URL}/api/users", headers=admin_headers).json()
        non_admin = next((u for u in users if u["email"] != ADMIN_EMAIL), None)
        
        response = requests.put(
            f"{BASE_URL}/api/users/{non_admin['_id']}/role",
            json={"role": "superadmin"},
            headers=admin_headers
        )
        assert response.status_code == 400
        assert "invalid role" in response.json().get("detail", "").lower()
        print("✓ Invalid role correctly rejected")
    
    def test_admin_can_delete_user(self, admin_headers):
        """Test DELETE /users/:id - Admin can delete users"""
        # Create a test user to delete
        unique_id = uuid.uuid4().hex[:6]
        requests.post(f"{BASE_URL}/api/auth/register", json={
            "name": f"TEST_Delete_{unique_id}",
            "email": f"test_delete_{unique_id}@test.com",
            "password": "testpass123"
        })
        
        # Get user ID
        users = requests.get(f"{BASE_URL}/api/users", headers=admin_headers).json()
        test_user = next((u for u in users if f"test_delete_{unique_id}" in u["email"]), None)
        assert test_user is not None
        
        # Delete user
        response = requests.delete(
            f"{BASE_URL}/api/users/{test_user['_id']}",
            headers=admin_headers
        )
        assert response.status_code == 200
        
        # Verify user was deleted
        users_after = requests.get(f"{BASE_URL}/api/users", headers=admin_headers).json()
        deleted_user = next((u for u in users_after if u["_id"] == test_user["_id"]), None)
        assert deleted_user is None, "User should be deleted"
        print("✓ Admin deleted user successfully")
    
    def test_admin_cannot_delete_self(self, admin_headers):
        """Test DELETE /users/:id - Admin cannot delete themselves"""
        users = requests.get(f"{BASE_URL}/api/users", headers=admin_headers).json()
        admin_user = next((u for u in users if u["email"] == ADMIN_EMAIL), None)
        
        response = requests.delete(
            f"{BASE_URL}/api/users/{admin_user['_id']}",
            headers=admin_headers
        )
        assert response.status_code == 400
        assert "yourself" in response.json().get("detail", "").lower()
        print("✓ Admin correctly prevented from deleting self")
    
    def test_manager_cannot_delete_users(self, manager_headers, admin_headers):
        """Test DELETE /users/:id - Manager cannot delete users"""
        users = requests.get(f"{BASE_URL}/api/users", headers=admin_headers).json()
        non_admin = next((u for u in users if u["email"] not in [ADMIN_EMAIL, MANAGER_EMAIL]), None)
        
        if non_admin:
            response = requests.delete(
                f"{BASE_URL}/api/users/{non_admin['_id']}",
                headers=manager_headers
            )
            assert response.status_code == 403
            print("✓ Manager correctly denied user deletion (403)")
        else:
            pytest.skip("No non-admin/manager user to test deletion")


# ═══════════════════════════════════════════
# Role-Based Content Access Tests
# ═══════════════════════════════════════════
class TestRoleBasedContentAccess:
    """Tests for role-based access to content operations"""
    
    def test_manager_can_create_lead(self, manager_headers):
        """Test POST /leads - Manager can create leads"""
        unique_id = uuid.uuid4().hex[:6]
        response = requests.post(f"{BASE_URL}/api/leads", json={
            "name": f"TEST_ManagerLead_{unique_id}",
            "email": f"manager_lead_{unique_id}@test.com",
            "company": "ManagerTestCorp",
            "industry": "Software B2B"
        }, headers=manager_headers)
        
        assert response.status_code == 200
        lead = response.json()
        assert lead["name"] == f"TEST_ManagerLead_{unique_id}"
        print("✓ Manager can create leads")
    
    def test_regular_user_cannot_create_lead(self, regular_user_headers):
        """Test POST /leads - Regular user cannot create leads"""
        headers, _ = regular_user_headers
        unique_id = uuid.uuid4().hex[:6]
        response = requests.post(f"{BASE_URL}/api/leads", json={
            "name": f"TEST_UserLead_{unique_id}",
            "email": f"user_lead_{unique_id}@test.com",
            "company": "UserTestCorp",
            "industry": "Software B2B"
        }, headers=headers)
        
        assert response.status_code == 403
        print("✓ Regular user correctly denied lead creation (403)")
    
    def test_manager_can_delete_template(self, manager_headers):
        """Test DELETE /email-templates/:id - Manager can delete templates"""
        # First create a template
        unique_id = uuid.uuid4().hex[:6]
        create_resp = requests.post(f"{BASE_URL}/api/email-templates", json={
            "name": f"TEST_ManagerTemplate_{unique_id}",
            "subject": "Test Subject",
            "blocks": [{"type": "text", "content": "Test content"}],
            "industry": "general"
        }, headers=manager_headers)
        
        assert create_resp.status_code == 200
        template = create_resp.json()
        
        # Delete the template
        delete_resp = requests.delete(
            f"{BASE_URL}/api/email-templates/{template['id']}",
            headers=manager_headers
        )
        assert delete_resp.status_code == 200
        print("✓ Manager can delete templates")
    
    def test_regular_user_cannot_delete_template(self, regular_user_headers, admin_headers):
        """Test DELETE /email-templates/:id - Regular user cannot delete templates"""
        headers, _ = regular_user_headers
        
        # Get existing templates
        templates = requests.get(f"{BASE_URL}/api/email-templates", headers=admin_headers).json()
        if len(templates) == 0:
            pytest.skip("No templates to test deletion")
        
        template = templates[0]
        response = requests.delete(
            f"{BASE_URL}/api/email-templates/{template['id']}",
            headers=headers
        )
        assert response.status_code == 403
        print("✓ Regular user correctly denied template deletion (403)")
    
    def test_manager_can_delete_content(self, manager_headers):
        """Test DELETE /content/:id - Manager can delete content"""
        # First create content
        unique_id = uuid.uuid4().hex[:6]
        create_resp = requests.post(f"{BASE_URL}/api/content/generate", json={
            "type": "post",
            "prompt": f"Test content {unique_id}",
            "industry": "Software B2B"
        }, headers=manager_headers)
        
        assert create_resp.status_code == 200
        content = create_resp.json()
        
        # Delete the content
        delete_resp = requests.delete(
            f"{BASE_URL}/api/content/{content['id']}",
            headers=manager_headers
        )
        assert delete_resp.status_code == 200
        print("✓ Manager can delete content")
    
    def test_regular_user_cannot_delete_content(self, regular_user_headers, admin_headers):
        """Test DELETE /content/:id - Regular user cannot delete content"""
        headers, _ = regular_user_headers
        
        # Get existing content
        content_list = requests.get(f"{BASE_URL}/api/content", headers=admin_headers).json()
        if len(content_list) == 0:
            pytest.skip("No content to test deletion")
        
        content = content_list[0]
        response = requests.delete(
            f"{BASE_URL}/api/content/{content['id']}",
            headers=headers
        )
        assert response.status_code == 403
        print("✓ Regular user correctly denied content deletion (403)")
    
    def test_manager_can_delete_pdf(self, manager_headers):
        """Test DELETE /pdfs/:id - Manager can delete PDFs"""
        # First create a PDF
        unique_id = uuid.uuid4().hex[:6]
        create_resp = requests.post(f"{BASE_URL}/api/pdfs/generate", json={
            "name": f"TEST_ManagerPDF_{unique_id}",
            "type": "report",
            "company": "TestCorp",
            "industry": "Software B2B"
        }, headers=manager_headers)
        
        assert create_resp.status_code == 200
        pdf = create_resp.json()
        
        # Delete the PDF
        delete_resp = requests.delete(
            f"{BASE_URL}/api/pdfs/{pdf['id']}",
            headers=manager_headers
        )
        assert delete_resp.status_code == 200
        print("✓ Manager can delete PDFs")
    
    def test_regular_user_cannot_delete_pdf(self, regular_user_headers, admin_headers):
        """Test DELETE /pdfs/:id - Regular user cannot delete PDFs"""
        headers, _ = regular_user_headers
        
        # Get existing PDFs
        pdfs = requests.get(f"{BASE_URL}/api/pdfs", headers=admin_headers).json()
        if len(pdfs) == 0:
            pytest.skip("No PDFs to test deletion")
        
        pdf = pdfs[0]
        response = requests.delete(
            f"{BASE_URL}/api/pdfs/{pdf['id']}",
            headers=headers
        )
        assert response.status_code == 403
        print("✓ Regular user correctly denied PDF deletion (403)")


# ═══════════════════════════════════════════
# Email Configuration Tests
# ═══════════════════════════════════════════
class TestEmailConfiguration:
    """Tests for email configuration endpoints"""
    
    def test_email_config_status(self, admin_headers):
        """Test GET /email-config/status returns correct status"""
        response = requests.get(f"{BASE_URL}/api/email-config/status", headers=admin_headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "sendgrid_configured" in data
        assert "mode" in data
        assert "sender_email" in data
        
        # Without SendGrid key, should be in simulation mode
        assert data["mode"] == "simulation", "Should be in simulation mode without SendGrid key"
        assert data["sendgrid_configured"] == False
        print(f"✓ Email config status: mode={data['mode']}, configured={data['sendgrid_configured']}")
    
    def test_email_test_endpoint(self, admin_headers):
        """Test POST /email-config/test sends test email"""
        response = requests.post(f"{BASE_URL}/api/email-config/test", json={
            "email": ADMIN_EMAIL
        }, headers=admin_headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "status" in data
        assert data["status"] in ["sent", "simulated"]
        assert "provider" in data
        print(f"✓ Email test: status={data['status']}, provider={data['provider']}")
    
    def test_email_config_requires_admin(self, manager_headers):
        """Test email config test requires admin role"""
        response = requests.post(f"{BASE_URL}/api/email-config/test", json={
            "email": MANAGER_EMAIL
        }, headers=manager_headers)
        
        assert response.status_code == 403
        print("✓ Email config test correctly requires admin role")


# ═══════════════════════════════════════════
# Template Editor Tests
# ═══════════════════════════════════════════
class TestTemplateEditor:
    """Tests for template editor with blocks"""
    
    def test_create_template_with_blocks(self, admin_headers):
        """Test POST /email-templates creates template with blocks"""
        unique_id = uuid.uuid4().hex[:6]
        blocks = [
            {"type": "header", "text": "Welcome!", "subtitle": "We're glad you're here"},
            {"type": "text", "content": "Thank you for joining us..."},
            {"type": "button", "text": "Get Started", "url": "https://example.com", "color": "#d4a843"},
            {"type": "two_column", "left_content": "Left side", "right_content": "Right side"},
            {"type": "divider"},
            {"type": "social_links", "links": [{"platform": "linkedin", "url": "https://linkedin.com"}]},
            {"type": "footer", "text": "Nextcore Agent"}
        ]
        
        response = requests.post(f"{BASE_URL}/api/email-templates", json={
            "name": f"TEST_BlockTemplate_{unique_id}",
            "subject": "Test Subject with Blocks",
            "blocks": blocks,
            "industry": "Software B2B"
        }, headers=admin_headers)
        
        assert response.status_code == 200
        template = response.json()
        
        assert template["name"] == f"TEST_BlockTemplate_{unique_id}"
        assert template["subject"] == "Test Subject with Blocks"
        assert len(template["blocks"]) == 7
        assert template["blocks"][0]["type"] == "header"
        assert template["blocks"][2]["type"] == "button"
        print(f"✓ Template created with {len(template['blocks'])} blocks")
    
    def test_update_template_blocks(self, admin_headers):
        """Test PUT /email-templates/:id updates blocks"""
        # Create template first
        unique_id = uuid.uuid4().hex[:6]
        create_resp = requests.post(f"{BASE_URL}/api/email-templates", json={
            "name": f"TEST_UpdateBlocks_{unique_id}",
            "subject": "Original Subject",
            "blocks": [{"type": "text", "content": "Original content"}],
            "industry": "general"
        }, headers=admin_headers)
        
        template = create_resp.json()
        
        # Update with new blocks
        new_blocks = [
            {"type": "header", "text": "Updated Header", "subtitle": "New subtitle"},
            {"type": "text", "content": "Updated content"},
            {"type": "button", "text": "Click Me", "url": "#", "color": "#ff0000"}
        ]
        
        update_resp = requests.put(
            f"{BASE_URL}/api/email-templates/{template['id']}",
            json={
                "name": f"TEST_UpdateBlocks_{unique_id}_Updated",
                "subject": "Updated Subject",
                "blocks": new_blocks
            },
            headers=admin_headers
        )
        
        assert update_resp.status_code == 200
        
        # Verify update
        templates = requests.get(f"{BASE_URL}/api/email-templates", headers=admin_headers).json()
        updated = next((t for t in templates if t["id"] == template["id"]), None)
        
        assert updated is not None
        assert updated["subject"] == "Updated Subject"
        assert len(updated["blocks"]) == 3
        assert updated["blocks"][0]["type"] == "header"
        print("✓ Template blocks updated successfully")
    
    def test_template_block_types(self, admin_headers):
        """Test all block types are supported"""
        unique_id = uuid.uuid4().hex[:6]
        all_block_types = [
            {"type": "header", "text": "Header", "subtitle": "Subtitle"},
            {"type": "text", "content": "Text content"},
            {"type": "button", "text": "Button", "url": "#", "color": "#d4a843"},
            {"type": "image", "url": "https://example.com/img.jpg", "alt": "Image"},
            {"type": "two_column", "left_content": "Left", "right_content": "Right"},
            {"type": "divider"},
            {"type": "social_links", "links": [{"platform": "twitter", "url": "#"}]},
            {"type": "video_embed", "thumbnail_url": "#", "video_url": "#"},
            {"type": "footer", "text": "Footer"}
        ]
        
        response = requests.post(f"{BASE_URL}/api/email-templates", json={
            "name": f"TEST_AllBlocks_{unique_id}",
            "subject": "All Block Types",
            "blocks": all_block_types,
            "industry": "general"
        }, headers=admin_headers)
        
        assert response.status_code == 200
        template = response.json()
        assert len(template["blocks"]) == 9
        
        block_types = [b["type"] for b in template["blocks"]]
        expected_types = ["header", "text", "button", "image", "two_column", "divider", "social_links", "video_embed", "footer"]
        assert block_types == expected_types
        print(f"✓ All {len(expected_types)} block types supported")


# ═══════════════════════════════════════════
# Manager User Verification
# ═══════════════════════════════════════════
class TestManagerUserExists:
    """Verify manager user is seeded correctly"""
    
    def test_manager_user_exists(self, admin_headers):
        """Test manager user exists with correct role"""
        users = requests.get(f"{BASE_URL}/api/users", headers=admin_headers).json()
        manager = next((u for u in users if u["email"] == MANAGER_EMAIL), None)
        
        assert manager is not None, "Manager user should exist"
        assert manager["role"] == "manager", "Manager should have manager role"
        print(f"✓ Manager user exists: {manager['email']} with role {manager['role']}")
    
    def test_manager_can_login(self):
        """Test manager can login with correct credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": MANAGER_EMAIL,
            "password": MANAGER_PASSWORD
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "manager"
        assert "access_token" in data
        print("✓ Manager can login successfully")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
