from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.responses import StreamingResponse
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
import os
import logging
import bcrypt
import jwt as pyjwt
import uuid
import io
import csv
import json
import asyncio
from datetime import datetime, timezone, timedelta
from pydantic import BaseModel, Field
from typing import List, Optional
import random

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api_router = APIRouter(prefix="/api")

JWT_ALGORITHM = "HS256"

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════
# WebSocket Notification Manager
# ═══════════════════════════════════════════
class NotificationManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
        self.notification_log: list[dict] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, notification: dict):
        notification["id"] = str(uuid.uuid4())
        notification["timestamp"] = datetime.now(timezone.utc).isoformat()
        self.notification_log.append(notification)
        # Keep only last 100 notifications
        if len(self.notification_log) > 100:
            self.notification_log = self.notification_log[-100:]
        # Store in DB
        await db.notifications.insert_one({**notification, "_id_str": notification["id"]})
        # Broadcast to all connected clients
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(notification)
            except Exception:
                disconnected.append(connection)
        for conn in disconnected:
            self.disconnect(conn)

    def get_recent(self, limit=20):
        return self.notification_log[-limit:]

notifier = NotificationManager()

# ═══════════════════════════════════════════
# Password Helpers
# ═══════════════════════════════════════════
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))

def get_jwt_secret():
    return os.environ["JWT_SECRET"]

def create_access_token(user_id: str, email: str) -> str:
    payload = {"sub": user_id, "email": email, "exp": datetime.now(timezone.utc) + timedelta(hours=24), "type": "access"}
    return pyjwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)

def create_refresh_token(user_id: str) -> str:
    payload = {"sub": user_id, "exp": datetime.now(timezone.utc) + timedelta(days=7), "type": "refresh"}
    return pyjwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)

async def get_current_user(request: Request) -> dict:
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = pyjwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        user["_id"] = str(user["_id"])
        user.pop("password_hash", None)
        return user
    except pyjwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except pyjwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ═══════════════════════════════════════════
# Role-Based Permission Helpers
# ═══════════════════════════════════════════
# Roles: admin (full access), manager (manage content, no user mgmt), user (view + limited create)
ROLE_HIERARCHY = {"admin": 3, "manager": 2, "user": 1}

def require_role(user: dict, min_role: str):
    user_level = ROLE_HIERARCHY.get(user.get("role", "user"), 1)
    required_level = ROLE_HIERARCHY.get(min_role, 1)
    if user_level < required_level:
        raise HTTPException(status_code=403, detail=f"Requires {min_role} role or higher")

async def get_admin_user(request: Request) -> dict:
    user = await get_current_user(request)
    require_role(user, "admin")
    return user

async def get_manager_user(request: Request) -> dict:
    user = await get_current_user(request)
    require_role(user, "manager")
    return user

# ═══════════════════════════════════════════
# SendGrid Email Service
# ═══════════════════════════════════════════
async def send_email_sendgrid(to_email: str, subject: str, html_content: str) -> dict:
    """Send email via SendGrid. Falls back to simulation if no API key."""
    sendgrid_key = os.environ.get("SENDGRID_API_KEY", "")
    sender_email = os.environ.get("SENDER_EMAIL", "noreply@nextcore.agent")

    if sendgrid_key and sendgrid_key != "your_sendgrid_api_key_here":
        try:
            from sendgrid import SendGridAPIClient
            from sendgrid.helpers.mail import Mail
            message = Mail(from_email=sender_email, to_emails=to_email, subject=subject, html_content=html_content)
            sg = SendGridAPIClient(sendgrid_key)
            response = sg.send(message)
            logger.info(f"SendGrid email sent to {to_email}, status: {response.status_code}")
            return {"status": "sent", "provider": "sendgrid", "status_code": response.status_code}
        except Exception as e:
            logger.error(f"SendGrid error: {e}")
            return {"status": "failed", "provider": "sendgrid", "error": str(e)}
    else:
        # Simulation mode - log the email
        logger.info(f"[SIMULATED EMAIL] To: {to_email} | Subject: {subject}")
        return {"status": "simulated", "provider": "simulation", "note": "Add SENDGRID_API_KEY to .env for real sending"}

# ═══════════════════════════════════════════
# PDF Generation with ReportLab
# ═══════════════════════════════════════════
def generate_branded_pdf(doc_name: str, doc_type: str, company: str, industry: str, lead_name: str) -> bytes:
    """Generate a branded Nextcore Agent PDF document."""
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.colors import HexColor
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.enums import TA_CENTER, TA_LEFT

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch, leftMargin=0.75*inch, rightMargin=0.75*inch)

    styles = getSampleStyleSheet()
    gold = HexColor('#d4a843')
    dark_bg = HexColor('#0a0e17')
    dark_surface = HexColor('#111827')
    white = HexColor('#e8edf5')
    muted = HexColor('#8896a8')

    # Custom styles
    title_style = ParagraphStyle('CustomTitle', parent=styles['Title'], fontSize=24, textColor=HexColor('#1a1a2e'), spaceAfter=6, fontName='Helvetica-Bold')
    subtitle_style = ParagraphStyle('CustomSubtitle', parent=styles['Normal'], fontSize=12, textColor=HexColor('#555577'), spaceAfter=20)
    heading_style = ParagraphStyle('CustomHeading', parent=styles['Heading2'], fontSize=16, textColor=HexColor('#1a1a2e'), spaceBefore=20, spaceAfter=10, fontName='Helvetica-Bold')
    body_style = ParagraphStyle('CustomBody', parent=styles['Normal'], fontSize=11, textColor=HexColor('#333344'), leading=16)
    small_style = ParagraphStyle('Small', parent=styles['Normal'], fontSize=9, textColor=HexColor('#777799'))
    center_style = ParagraphStyle('Center', parent=styles['Normal'], fontSize=10, textColor=HexColor('#777799'), alignment=TA_CENTER)

    elements = []

    # Header bar
    header_data = [['NEXTCORE AGENT', doc_type.upper()]]
    header_table = Table(header_data, colWidths=[4*inch, 3*inch])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), HexColor('#1a1a2e')),
        ('TEXTCOLOR', (0, 0), (0, 0), gold),
        ('TEXTCOLOR', (1, 0), (1, 0), HexColor('#e8edf5')),
        ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, 0), 'Helvetica'),
        ('FONTSIZE', (0, 0), (0, 0), 14),
        ('FONTSIZE', (1, 0), (1, 0), 10),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (0, 0), 15),
        ('RIGHTPADDING', (1, 0), (1, 0), 15),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 20))

    # Document title
    elements.append(Paragraph(doc_name, title_style))
    date_str = datetime.now(timezone.utc).strftime("%B %d, %Y")
    elements.append(Paragraph(f"Generated on {date_str}", subtitle_style))

    # Gold divider
    divider_data = [[''] ]
    divider_table = Table(divider_data, colWidths=[7*inch])
    divider_table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), gold), ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]))
    elements.append(divider_table)
    elements.append(Spacer(1, 15))

    # Document details table
    details = []
    if company:
        details.append(['Company:', company])
    if industry:
        details.append(['Industry:', industry])
    if lead_name:
        details.append(['Lead:', lead_name])
    details.append(['Document Type:', doc_type.capitalize()])
    details.append(['Reference ID:', str(uuid.uuid4())[:8].upper()])

    if details:
        detail_table = Table(details, colWidths=[1.5*inch, 5.5*inch])
        detail_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), HexColor('#1a1a2e')),
            ('TEXTCOLOR', (1, 0), (1, -1), HexColor('#333344')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('LINEBELOW', (0, -1), (-1, -1), 0.5, HexColor('#ddddee')),
        ]))
        elements.append(detail_table)
        elements.append(Spacer(1, 20))

    # Content sections based on doc type
    if doc_type == "report":
        elements.append(Paragraph("Executive Summary", heading_style))
        elements.append(Paragraph(f"This report provides a comprehensive analysis of {company or 'operations'} performance metrics, key findings, and strategic recommendations for the {industry or 'target'} sector. Our data-driven approach ensures actionable insights for decision-makers.", body_style))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph("Key Metrics", heading_style))
        metrics = [['Metric', 'Value', 'Change', 'Status'],
                   ['Conversion Rate', '13.6%', '+3.2%', 'Improving'],
                   ['Lead Score Avg', '54.2', '+8.1', 'On Track'],
                   ['Response Rate', '42%', '+5%', 'Improving'],
                   ['Campaign ROI', '3.2x', '+0.4x', 'Exceeding']]
        metric_table = Table(metrics, colWidths=[2*inch, 1.5*inch, 1.5*inch, 2*inch])
        metric_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1a1a2e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), HexColor('#ffffff')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#ddddee')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [HexColor('#ffffff'), HexColor('#f8f8fc')]),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(metric_table)
        elements.append(Spacer(1, 15))
        elements.append(Paragraph("Recommendations", heading_style))
        elements.append(Paragraph("1. Increase LinkedIn outreach frequency by 20% to capitalize on high response rates.", body_style))
        elements.append(Paragraph("2. Implement A/B testing on email subject lines to improve open rates.", body_style))
        elements.append(Paragraph("3. Focus resources on Ad Tech and Healthcare sectors showing highest conversion potential.", body_style))

    elif doc_type == "contract":
        elements.append(Paragraph("Service Agreement", heading_style))
        elements.append(Paragraph(f"This Service Agreement ('Agreement') is entered into between Nextcore Agent ('Provider') and {company or 'Client'} ('Client') for the provision of multi-channel outreach and analytics services.", body_style))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph("Scope of Services", heading_style))
        elements.append(Paragraph("Provider shall deliver the following services:", body_style))
        elements.append(Paragraph("- Multi-channel lead outreach (Email, LinkedIn, WhatsApp, Phone)", body_style))
        elements.append(Paragraph("- AI-powered email tracking and engagement scoring", body_style))
        elements.append(Paragraph("- Analytics dashboard with predictive insights", body_style))
        elements.append(Paragraph("- Content generation for marketing campaigns", body_style))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph("Terms & Conditions", heading_style))
        elements.append(Paragraph("This agreement shall be effective for a period of 12 months from the date of execution. Either party may terminate this agreement with 30 days written notice.", body_style))

    elif doc_type == "proposal":
        elements.append(Paragraph("Business Proposal", heading_style))
        elements.append(Paragraph(f"Dear {lead_name or 'Valued Partner'},", body_style))
        elements.append(Spacer(1, 6))
        elements.append(Paragraph(f"We are pleased to present this proposal for {company or 'your organization'} to leverage Nextcore Agent's multi-channel outreach platform. Our solution is specifically designed for the {industry or 'B2B'} sector.", body_style))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph("Proposed Solution", heading_style))
        pricing = [['Tier', 'Features', 'Monthly Cost'],
                   ['Starter', 'Email + LinkedIn outreach, Basic analytics', '$299/mo'],
                   ['Professional', 'All channels, AI content, PDF tools', '$599/mo'],
                   ['Enterprise', 'Custom integrations, Dedicated support', '$999/mo']]
        pricing_table = Table(pricing, colWidths=[1.5*inch, 3.5*inch, 2*inch])
        pricing_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), gold),
            ('TEXTCOLOR', (0, 0), (-1, 0), HexColor('#1a1a2e')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#ddddee')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [HexColor('#ffffff'), HexColor('#f8f8fc')]),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(pricing_table)

    elif doc_type == "invoice":
        elements.append(Paragraph("Invoice", heading_style))
        inv_num = f"INV-{datetime.now().strftime('%Y%m')}-{random.randint(100,999)}"
        elements.append(Paragraph(f"Invoice Number: {inv_num}", body_style))
        elements.append(Paragraph(f"Bill To: {company or 'Client'}", body_style))
        elements.append(Spacer(1, 10))
        items = [['Description', 'Qty', 'Unit Price', 'Total'],
                 ['Multi-channel Outreach License', '1', '$599.00', '$599.00'],
                 ['AI Content Generation Add-on', '1', '$199.00', '$199.00'],
                 ['PDF Tools Module', '1', '$99.00', '$99.00'],
                 ['', '', 'Subtotal:', '$897.00'],
                 ['', '', 'Tax (10%):', '$89.70'],
                 ['', '', 'Total:', '$986.70']]
        inv_table = Table(items, colWidths=[3*inch, 1*inch, 1.5*inch, 1.5*inch])
        inv_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1a1a2e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), HexColor('#ffffff')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (2, -3), (2, -1), 'Helvetica-Bold'),
            ('FONTNAME', (3, -1), (3, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -4), 0.5, HexColor('#ddddee')),
            ('LINEABOVE', (2, -3), (-1, -3), 1, HexColor('#ddddee')),
            ('LINEABOVE', (2, -1), (-1, -1), 1.5, HexColor('#1a1a2e')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(inv_table)
    else:
        elements.append(Paragraph("Document Content", heading_style))
        elements.append(Paragraph(f"This is a {doc_type} document for {company or 'the client'} in the {industry or 'target'} industry.", body_style))

    # Footer
    elements.append(Spacer(1, 30))
    footer_data = [['Nextcore Agent - Multi-channel Outreach & Analytics Platform']]
    footer_table = Table(footer_data, colWidths=[7*inch])
    footer_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), HexColor('#f0f0f5')),
        ('TEXTCOLOR', (0, 0), (-1, -1), HexColor('#777799')),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(footer_table)

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()


# ═══════════════════════════════════════════
# Models
# ═══════════════════════════════════════════
class RegisterInput(BaseModel):
    name: str
    email: str
    password: str

class LoginInput(BaseModel):
    email: str
    password: str

class LeadCreate(BaseModel):
    name: str
    email: str
    company: str
    industry: str
    phone: Optional[str] = ""
    linkedin_url: Optional[str] = ""

class OutreachCreate(BaseModel):
    lead_id: str
    channel: str
    message: str
    subject: Optional[str] = ""

class TemplateCreate(BaseModel):
    name: str
    subject: str
    blocks: list
    industry: Optional[str] = "general"

class ContentCreate(BaseModel):
    type: str
    prompt: str
    industry: Optional[str] = ""

class PdfCreate(BaseModel):
    name: str
    type: str
    company: Optional[str] = ""
    industry: Optional[str] = ""
    lead_name: Optional[str] = ""
    tags: Optional[list] = []

class EmailSendInput(BaseModel):
    lead_id: str
    subject: str
    message: str

class CampaignCreate(BaseModel):
    name: str
    steps: list  # [{day: 1, subject: "...", message: "...", channel: "email"}]
    industry: Optional[str] = ""

class CampaignAssign(BaseModel):
    lead_ids: list

class ABTestCreate(BaseModel):
    name: str
    lead_ids: list
    variant_a: dict  # {subject: "...", message: "..."}
    variant_b: dict  # {subject: "...", message: "..."}
    channel: Optional[str] = "email"
    winner_metric: Optional[str] = "open_rate"  # open_rate or click_rate

class WorkspaceCreate(BaseModel):
    name: str
    description: Optional[str] = ""

class WorkspaceInvite(BaseModel):
    email: str
    role: Optional[str] = "user"

# ═══════════════════════════════════════════
# WebSocket Endpoint
# ═══════════════════════════════════════════
@app.websocket("/ws/notifications")
async def websocket_notifications(websocket: WebSocket):
    await notifier.connect(websocket)
    try:
        # Send recent notifications on connect
        recent = notifier.get_recent(20)
        for n in recent:
            try:
                await websocket.send_json(n)
            except Exception:
                break
        # Keep connection alive
        while True:
            data = await websocket.receive_text()
            # Client can send ping/pong
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        notifier.disconnect(websocket)

# ═══════════════════════════════════════════
# Notifications endpoint (REST fallback)
# ═══════════════════════════════════════════
@api_router.get("/notifications")
async def get_notifications(request: Request):
    await get_current_user(request)
    notifications = await db.notifications.find({}, {"_id": 0}).sort("timestamp", -1).to_list(50)
    return notifications

@api_router.post("/notifications/mark-read")
async def mark_notifications_read(request: Request):
    await get_current_user(request)
    body = await request.json()
    ids = body.get("ids", [])
    if ids:
        await db.notifications.update_many({"id": {"$in": ids}}, {"$set": {"read": True}})
    return {"message": "Marked as read"}

# ═══════════════════════════════════════════
# Auth Routes
# ═══════════════════════════════════════════
@api_router.get("/")
async def root():
    return {"message": "Nextcore Agent API"}

@api_router.post("/auth/register")
async def register(input: RegisterInput, response: Response):
    email = input.email.lower().strip()
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user_doc = {"email": email, "name": input.name, "password_hash": hash_password(input.password), "role": "user", "created_at": datetime.now(timezone.utc)}
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=86400, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=False, samesite="lax", max_age=604800, path="/")
    return {"access_token": access_token, "token_type": "bearer", "_id": user_id, "email": email, "name": input.name, "role": "user"}

@api_router.post("/auth/login")
async def login(input: LoginInput, response: Response):
    email = input.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(input.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    user_id = str(user["_id"])
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=86400, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=False, samesite="lax", max_age=604800, path="/")
    return {"access_token": access_token, "token_type": "bearer", "_id": user_id, "email": email, "name": user["name"], "role": user.get("role", "user")}

@api_router.get("/auth/me")
async def get_me(request: Request):
    return await get_current_user(request)

@api_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/")
    return {"message": "Logged out"}

# ═══════════════════════════════════════════
# User Management Routes (Admin Only)
# ═══════════════════════════════════════════
@api_router.get("/users")
async def list_users(request: Request):
    user = await get_admin_user(request)
    users = await db.users.find({}, {"password_hash": 0}).to_list(1000)
    for u in users:
        u["_id"] = str(u["_id"])
    return users

@api_router.put("/users/{user_id}/role")
async def update_user_role(user_id: str, request: Request):
    admin = await get_admin_user(request)
    body = await request.json()
    new_role = body.get("role")
    if new_role not in ["admin", "manager", "user"]:
        raise HTTPException(status_code=400, detail="Invalid role. Must be admin, manager, or user")
    if user_id == admin["_id"]:
        raise HTTPException(status_code=400, detail="Cannot change your own role")
    result = await db.users.update_one({"_id": ObjectId(user_id)}, {"$set": {"role": new_role}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": f"Role updated to {new_role}"}

@api_router.delete("/users/{user_id}")
async def delete_user(user_id: str, request: Request):
    admin = await get_admin_user(request)
    if user_id == admin["_id"]:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    result = await db.users.delete_one({"_id": ObjectId(user_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted"}

# ═══════════════════════════════════════════
# Email Settings (Admin)
# ═══════════════════════════════════════════
@api_router.post("/email-config/test")
async def test_email_config(request: Request):
    user = await get_admin_user(request)
    body = await request.json()
    test_email = body.get("email", user["email"])
    result = await send_email_sendgrid(test_email, "Nextcore Agent - Email Test", "<div style='font-family:sans-serif;'><h2 style='color:#d4a843;'>Email Configuration Successful!</h2><p>Your Nextcore Agent email integration is working correctly.</p><p style='color:#888;font-size:12px;'>Sent from Nextcore Agent Platform</p></div>")
    return result

# ═══════════════════════════════════════════
# Leads Routes (with CSV Import/Export)
# ═══════════════════════════════════════════
@api_router.get("/leads")
async def get_leads(request: Request, status: Optional[str] = None, industry: Optional[str] = None, search: Optional[str] = None):
    await get_current_user(request)
    query = {}
    if status:
        query["status"] = status
    if industry:
        query["industry"] = industry
    if search:
        query["$or"] = [{"name": {"$regex": search, "$options": "i"}}, {"email": {"$regex": search, "$options": "i"}}, {"company": {"$regex": search, "$options": "i"}}]
    leads = await db.leads.find(query, {"_id": 0}).sort("score", -1).to_list(1000)
    return leads

@api_router.get("/leads/export/csv")
async def export_leads_csv(request: Request):
    await get_current_user(request)
    leads = await db.leads.find({}, {"_id": 0}).sort("score", -1).to_list(10000)
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["name", "email", "company", "industry", "phone", "linkedin_url", "status", "score"])
    writer.writeheader()
    for lead in leads:
        writer.writerow({
            "name": lead.get("name", ""),
            "email": lead.get("email", ""),
            "company": lead.get("company", ""),
            "industry": lead.get("industry", ""),
            "phone": lead.get("phone", ""),
            "linkedin_url": lead.get("linkedin_url", ""),
            "status": lead.get("status", ""),
            "score": lead.get("score", 0),
        })
    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=nextcore_leads_export.csv"}
    )

@api_router.post("/leads/import/csv")
async def import_leads_csv(request: Request, file: UploadFile = File(...)):
    user = await get_current_user(request)
    require_role(user, "manager")
    content = await file.read()
    text = content.decode("utf-8")
    reader = csv.DictReader(io.StringIO(text))
    imported = 0
    errors = []
    for i, row in enumerate(reader):
        try:
            name = row.get("name", "").strip()
            email = row.get("email", "").strip()
            company = row.get("company", "").strip()
            industry = row.get("industry", "").strip()
            if not name or not email:
                errors.append(f"Row {i+2}: name and email are required")
                continue
            # Check for duplicate
            existing = await db.leads.find_one({"email": email})
            if existing:
                errors.append(f"Row {i+2}: {email} already exists")
                continue
            lead_doc = {
                "id": str(uuid.uuid4()),
                "name": name,
                "email": email,
                "company": company,
                "industry": industry,
                "phone": row.get("phone", "").strip(),
                "linkedin_url": row.get("linkedin_url", "").strip(),
                "status": row.get("status", "new").strip() or "new",
                "score": int(row.get("score", 0) or 0),
                "created_at": datetime.now(timezone.utc).isoformat(),
                "created_by": user["email"],
                "outreach_history": [],
                "email_tracking": {"status": "none", "opens": 0, "clicks": 0, "replies": 0}
            }
            await db.leads.insert_one(lead_doc)
            imported += 1
        except Exception as e:
            errors.append(f"Row {i+2}: {str(e)}")
    # Notify about import
    if imported > 0:
        await notifier.broadcast({"type": "lead_imported", "message": f"{imported} leads imported via CSV", "count": imported, "by": user["email"]})
    return {"imported": imported, "errors": errors}

@api_router.get("/leads/{lead_id}")
async def get_lead(lead_id: str, request: Request):
    await get_current_user(request)
    lead = await db.leads.find_one({"id": lead_id}, {"_id": 0})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead

@api_router.post("/leads")
async def create_lead(input: LeadCreate, request: Request):
    user = await get_current_user(request)
    require_role(user, "manager")
    lead_doc = {
        "id": str(uuid.uuid4()), "name": input.name, "email": input.email, "company": input.company,
        "industry": input.industry, "phone": input.phone, "linkedin_url": input.linkedin_url,
        "status": "new", "score": random.randint(10, 50),
        "created_at": datetime.now(timezone.utc).isoformat(), "created_by": user["email"],
        "outreach_history": [], "email_tracking": {"status": "none", "opens": 0, "clicks": 0, "replies": 0}
    }
    await db.leads.insert_one(lead_doc)
    lead_doc.pop("_id", None)
    # Notify
    await notifier.broadcast({"type": "lead_added", "message": f"New lead added: {input.name} ({input.company})", "lead_name": input.name, "company": input.company, "by": user["email"]})
    await log_activity(user["email"], "created_lead", "lead", input.name, f"Company: {input.company}, Industry: {input.industry}")
    return lead_doc

@api_router.put("/leads/{lead_id}/status")
async def update_lead_status(lead_id: str, request: Request):
    await get_current_user(request)
    body = await request.json()
    new_status = body.get("status")
    if not new_status:
        raise HTTPException(status_code=400, detail="Status required")
    result = await db.leads.update_one({"id": lead_id}, {"$set": {"status": new_status}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"message": "Status updated"}

@api_router.delete("/leads/{lead_id}")
async def delete_lead(lead_id: str, request: Request):
    await get_current_user(request)
    await db.leads.delete_one({"id": lead_id})
    return {"message": "Lead deleted"}

# ═══════════════════════════════════════════
# Outreach Routes (with email sending + notifications)
# ═══════════════════════════════════════════
@api_router.get("/outreach")
async def get_outreach(request: Request, channel: Optional[str] = None):
    await get_current_user(request)
    query = {}
    if channel:
        query["channel"] = channel
    return await db.outreach.find(query, {"_id": 0}).sort("sent_at", -1).to_list(1000)

@api_router.post("/outreach")
async def create_outreach(input: OutreachCreate, request: Request):
    user = await get_current_user(request)
    lead = await db.leads.find_one({"id": input.lead_id}, {"_id": 0})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    outreach_doc = {
        "id": str(uuid.uuid4()), "lead_id": input.lead_id, "channel": input.channel,
        "message": input.message, "subject": input.subject, "status": "sent",
        "sent_at": datetime.now(timezone.utc).isoformat(), "sent_by": user["email"],
        "response": None, "response_at": None
    }
    await db.outreach.insert_one(outreach_doc)
    outreach_doc.pop("_id", None)
    await db.leads.update_one({"id": input.lead_id}, {"$push": {"outreach_history": {"channel": input.channel, "status": "sent", "date": datetime.now(timezone.utc).isoformat()}}})

    # If email channel, create tracking record AND send via SendGrid
    if input.channel == "email":
        email_doc = {
            "id": str(uuid.uuid4()), "lead_id": input.lead_id,
            "subject": input.subject or "No Subject", "body": f"<p>{input.message}</p>",
            "to_email": lead.get("email", ""), "status": "sent",
            "opens": 0, "clicks": 0, "replies": 0, "score": 0,
            "sent_at": datetime.now(timezone.utc).isoformat(), "sent_by": user["email"]
        }
        await db.emails.insert_one(email_doc)
        # Send real email
        result = await send_email_sendgrid(lead.get("email", ""), input.subject or "Nextcore Outreach", f"<div style='font-family:sans-serif;'><p>{input.message}</p><br><p style='color:#888;font-size:12px;'>Sent via Nextcore Agent</p></div>")
        if result["status"] == "sent":
            await db.emails.update_one({"id": email_doc["id"]}, {"$set": {"status": "delivered"}})

    # Notify
    await notifier.broadcast({"type": "outreach_sent", "message": f"{input.channel.capitalize()} outreach sent to {lead['name']}", "channel": input.channel, "lead_name": lead["name"], "by": user["email"]})
    await log_activity(user["email"], "sent_outreach", "outreach", lead["name"], f"Channel: {input.channel}")
    return outreach_doc

# ═══════════════════════════════════════════
# Send Direct Email Route
# ═══════════════════════════════════════════
@api_router.post("/emails/send")
async def send_direct_email(input: EmailSendInput, request: Request):
    user = await get_current_user(request)
    lead = await db.leads.find_one({"id": input.lead_id}, {"_id": 0})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    html_content = f"""<div style='font-family:sans-serif;max-width:600px;margin:0 auto;'>
    <div style='background:#1a1a2e;padding:15px 20px;border-radius:8px 8px 0 0;'>
        <span style='color:#d4a843;font-weight:bold;font-size:16px;'>Nextcore Agent</span>
    </div>
    <div style='padding:20px;background:#ffffff;border:1px solid #eee;border-top:none;border-radius:0 0 8px 8px;'>
        <p>{input.message}</p>
    </div>
    <p style='color:#888;font-size:11px;text-align:center;margin-top:10px;'>Sent via Nextcore Agent Platform</p>
    </div>"""

    result = await send_email_sendgrid(lead["email"], input.subject, html_content)

    # Track the email
    email_doc = {
        "id": str(uuid.uuid4()), "lead_id": input.lead_id,
        "subject": input.subject, "body": html_content, "to_email": lead["email"],
        "status": "delivered" if result["status"] == "sent" else "sent",
        "opens": 0, "clicks": 0, "replies": 0, "score": 0,
        "sent_at": datetime.now(timezone.utc).isoformat(), "sent_by": user["email"],
        "send_result": result
    }
    await db.emails.insert_one(email_doc)
    await notifier.broadcast({"type": "email_sent", "message": f"Email sent to {lead['name']} ({lead['email']})", "lead_name": lead["name"], "email": lead["email"], "by": user["email"]})
    email_doc.pop("_id", None)
    return {"email": email_doc, "send_result": result}

# ═══════════════════════════════════════════
# Email Tracking Routes (with notifications)
# ═══════════════════════════════════════════
@api_router.get("/emails")
async def get_emails(request: Request, search: Optional[str] = None):
    await get_current_user(request)
    query = {}
    if search:
        query["$or"] = [{"subject": {"$regex": search, "$options": "i"}}, {"to_email": {"$regex": search, "$options": "i"}}]
    return await db.emails.find(query, {"_id": 0}).sort("sent_at", -1).to_list(1000)

@api_router.post("/emails/{email_id}/simulate/{action}")
async def simulate_email_action(email_id: str, action: str, request: Request):
    user = await get_current_user(request)
    email = await db.emails.find_one({"id": email_id})
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    updates = {}
    if action == "open":
        updates = {"status": "opened", "opens": email.get("opens", 0) + 1, "score": max(email.get("score", 0), 35)}
    elif action == "click":
        updates = {"status": "clicked", "clicks": email.get("clicks", 0) + 1, "score": max(email.get("score", 0), 65)}
    elif action == "reply":
        updates = {"status": "replied", "replies": email.get("replies", 0) + 1, "score": max(email.get("score", 0), 90)}
    elif action == "bounce":
        updates = {"status": "bounced", "score": 0}
    elif action == "deliver":
        updates = {"status": "delivered"}
    else:
        raise HTTPException(status_code=400, detail="Invalid action")
    await db.emails.update_one({"id": email_id}, {"$set": updates})
    # Notify on open/click/reply
    if action in ["open", "click", "reply"]:
        await notifier.broadcast({"type": f"email_{action}ed", "message": f"Email to {email.get('to_email','')} was {action}ed", "email_to": email.get("to_email", ""), "subject": email.get("subject", ""), "action": action})
    return {"message": f"Email {action} simulated"}

# ═══════════════════════════════════════════
# Email Templates Routes
# ═══════════════════════════════════════════
@api_router.get("/email-templates")
async def get_templates(request: Request):
    await get_current_user(request)
    return await db.email_templates.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)

@api_router.post("/email-templates")
async def create_template(input: TemplateCreate, request: Request):
    user = await get_current_user(request)
    template_doc = {"id": str(uuid.uuid4()), "name": input.name, "subject": input.subject, "blocks": input.blocks, "industry": input.industry, "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat(), "created_by": user["email"]}
    await db.email_templates.insert_one(template_doc)
    template_doc.pop("_id", None)
    return template_doc

@api_router.put("/email-templates/{template_id}")
async def update_template(template_id: str, request: Request):
    await get_current_user(request)
    body = await request.json()
    body["updated_at"] = datetime.now(timezone.utc).isoformat()
    body.pop("_id", None)
    body.pop("id", None)
    await db.email_templates.update_one({"id": template_id}, {"$set": body})
    return {"message": "Template updated"}

@api_router.delete("/email-templates/{template_id}")
async def delete_template(template_id: str, request: Request):
    user = await get_current_user(request)
    require_role(user, "manager")
    await db.email_templates.delete_one({"id": template_id})
    return {"message": "Template deleted"}

# ═══════════════════════════════════════════
# Content Studio Routes
# ═══════════════════════════════════════════
@api_router.get("/content")
async def get_content(request: Request):
    await get_current_user(request)
    return await db.content.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)

@api_router.post("/content/generate")
async def generate_content(input: ContentCreate, request: Request):
    user = await get_current_user(request)
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        api_key = os.environ.get("EMERGENT_LLM_KEY", "")
        chat = LlmChat(api_key=api_key, session_id=f"content-{uuid.uuid4()}", system_message="You are a professional marketing content creator. Generate concise, engaging content.")
        chat.with_model("anthropic", "claude-sonnet-4-5-20250929")
        type_map = {"post": "LinkedIn post", "script": "marketing script", "video_prompt": "video scene prompt", "email": "outreach email"}
        content_type = type_map.get(input.type, input.type)
        prompt_text = f"Create a {content_type} for the {input.industry} industry. Prompt: {input.prompt}. Keep it professional and concise."
        generated = await chat.send_message(UserMessage(text=prompt_text))
    except Exception as e:
        logger.error(f"AI generation error: {e}")
        generated = f"[AI Generated] Sample {input.type} content for {input.industry}: {input.prompt}"
    content_doc = {"id": str(uuid.uuid4()), "type": input.type, "prompt": input.prompt, "content": generated, "industry": input.industry, "created_at": datetime.now(timezone.utc).isoformat(), "created_by": user["email"], "status": "draft", "scheduled_at": None, "platform": None}
    await db.content.insert_one(content_doc)
    content_doc.pop("_id", None)
    return content_doc

@api_router.put("/content/{content_id}")
async def update_content(content_id: str, request: Request):
    await get_current_user(request)
    body = await request.json()
    body.pop("_id", None)
    body.pop("id", None)
    await db.content.update_one({"id": content_id}, {"$set": body})
    return {"message": "Content updated"}

@api_router.delete("/content/{content_id}")
async def delete_content(content_id: str, request: Request):
    user = await get_current_user(request)
    require_role(user, "manager")
    await db.content.delete_one({"id": content_id})
    return {"message": "Content deleted"}

# ═══════════════════════════════════════════
# PDF Routes (with actual PDF generation + download)
# ═══════════════════════════════════════════
PDF_DIR = ROOT_DIR / "generated_pdfs"
PDF_DIR.mkdir(exist_ok=True)

@api_router.get("/pdfs")
async def get_pdfs(request: Request, search: Optional[str] = None):
    await get_current_user(request)
    query = {}
    if search:
        query["$or"] = [{"name": {"$regex": search, "$options": "i"}}, {"tags": {"$regex": search, "$options": "i"}}]
    return await db.pdfs.find(query, {"_id": 0}).sort("created_at", -1).to_list(100)

@api_router.post("/pdfs/generate")
async def generate_pdf_endpoint(input: PdfCreate, request: Request):
    user = await get_current_user(request)
    pdf_id = str(uuid.uuid4())
    filename = f"{pdf_id}.pdf"
    # Generate actual PDF
    pdf_bytes = generate_branded_pdf(input.name, input.type, input.company or "", input.industry or "", input.lead_name or "")
    # Save to disk
    pdf_path = PDF_DIR / filename
    pdf_path.write_bytes(pdf_bytes)
    size_kb = round(len(pdf_bytes) / 1024, 1)
    # Count pages (approximate)
    page_count = max(1, pdf_bytes.count(b'/Type /Page') - pdf_bytes.count(b'/Type /Pages'))
    if page_count < 1:
        page_count = 1
    pdf_doc = {
        "id": pdf_id, "name": input.name, "type": input.type, "status": "ready",
        "pages": page_count, "size_kb": size_kb, "filename": filename,
        "created_at": datetime.now(timezone.utc).isoformat(), "created_by": user["email"],
        "tags": input.tags if input.tags else [input.type, input.industry],
        "lead_name": input.lead_name, "company": input.company, "industry": input.industry
    }
    await db.pdfs.insert_one(pdf_doc)
    pdf_doc.pop("_id", None)
    return pdf_doc

@api_router.get("/pdfs/{pdf_id}/download")
async def download_pdf(pdf_id: str, request: Request):
    await get_current_user(request)
    pdf_doc = await db.pdfs.find_one({"id": pdf_id}, {"_id": 0})
    if not pdf_doc:
        raise HTTPException(status_code=404, detail="PDF not found")
    pdf_path = PDF_DIR / pdf_doc["filename"]
    if pdf_path.exists():
        pdf_bytes = pdf_path.read_bytes()
    else:
        # Regenerate if file missing
        pdf_bytes = generate_branded_pdf(pdf_doc["name"], pdf_doc["type"], pdf_doc.get("company", ""), pdf_doc.get("industry", ""), pdf_doc.get("lead_name", ""))
        pdf_path.write_bytes(pdf_bytes)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={pdf_doc['name'].replace(' ', '_')}.pdf"}
    )

@api_router.delete("/pdfs/{pdf_id}")
async def delete_pdf(pdf_id: str, request: Request):
    user = await get_current_user(request)
    require_role(user, "manager")
    pdf_doc = await db.pdfs.find_one({"id": pdf_id})
    if pdf_doc:
        pdf_path = PDF_DIR / pdf_doc.get("filename", "")
        if pdf_path.exists():
            pdf_path.unlink()
    await db.pdfs.delete_one({"id": pdf_id})
    return {"message": "PDF deleted"}

# ═══════════════════════════════════════════
# Analytics Routes
# ═══════════════════════════════════════════
@api_router.get("/analytics/overview")
async def get_analytics_overview(request: Request):
    await get_current_user(request)
    total_leads = await db.leads.count_documents({})
    total_outreach = await db.outreach.count_documents({})
    total_emails = await db.outreach.count_documents({"channel": "email"})
    converted = await db.leads.count_documents({"status": "converted"})
    qualified = await db.leads.count_documents({"status": "qualified"})
    conversion_rate = round((converted / total_leads * 100) if total_leads > 0 else 0, 1)
    channels = {}
    for ch in ["email", "linkedin", "whatsapp", "phone"]:
        sent = await db.outreach.count_documents({"channel": ch})
        responded = await db.outreach.count_documents({"channel": ch, "response": {"$ne": None}})
        rate = round((responded / sent * 100) if sent > 0 else 0, 1)
        channels[ch] = {"sent": sent, "response_rate": rate}
    industries = await db.leads.aggregate([
        {"$group": {"_id": "$industry", "leads": {"$sum": 1}, "converted": {"$sum": {"$cond": [{"$eq": ["$status", "converted"]}, 1, 0]}}}},
        {"$project": {"name": "$_id", "leads": 1, "converted": 1, "rate": {"$cond": [{"$gt": ["$leads", 0]}, {"$multiply": [{"$divide": ["$converted", "$leads"]}, 100]}, 0]}, "_id": 0}}
    ]).to_list(100)
    engaged = await db.leads.count_documents({"status": {"$in": ["engaged", "qualified", "converted"]}})
    engagement_rate = round((engaged / total_leads * 100) if total_leads > 0 else 0, 1)
    return {"total_leads": total_leads, "total_emails": total_emails, "total_outreach": total_outreach, "converted": converted, "qualified": qualified, "conversion_rate": conversion_rate, "engagement_rate": engagement_rate, "channel_stats": channels, "industry_stats": industries}

@api_router.get("/analytics/trends")
async def get_analytics_trends(request: Request):
    await get_current_user(request)
    trends = []
    base = datetime.now(timezone.utc) - timedelta(days=30)
    for i in range(30):
        d = base + timedelta(days=i)
        trends.append({"date": d.strftime("%Y-%m-%d"), "leads": random.randint(0, 15), "outreach": random.randint(0, 30), "conversions": random.randint(0, 5), "engagement": random.randint(30, 95)})
    return trends

@api_router.get("/analytics/predictions")
async def get_analytics_predictions(request: Request):
    await get_current_user(request)
    now = datetime.now(timezone.utc)
    predictions = []
    base_rate = 15
    for i in range(1, 7):
        month = now + timedelta(days=30 * i)
        rate = round(base_rate + i * random.uniform(1.5, 3.5), 1)
        leads = 22 + i * random.randint(2, 5)
        conf = max(60, 90 - i * 5)
        predictions.append({"month": month.strftime("%b %Y"), "predicted_conversion": rate, "predicted_leads": leads, "confidence": conf})
    return predictions

# ═══════════════════════════════════════════
# Email Status Check
# ═══════════════════════════════════════════
@api_router.get("/email-config/status")
async def get_email_config_status(request: Request):
    await get_current_user(request)
    key = os.environ.get("SENDGRID_API_KEY", "")
    has_key = bool(key and key != "your_sendgrid_api_key_here")
    return {"sendgrid_configured": has_key, "mode": "live" if has_key else "simulation", "sender_email": os.environ.get("SENDER_EMAIL", "noreply@nextcore.agent")}

# ═══════════════════════════════════════════
# Drip Campaign Routes
# ═══════════════════════════════════════════
@api_router.get("/campaigns")
async def list_campaigns(request: Request):
    await get_current_user(request)
    campaigns = await db.campaigns.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return campaigns

@api_router.post("/campaigns")
async def create_campaign(input: CampaignCreate, request: Request):
    user = await get_current_user(request)
    require_role(user, "manager")
    campaign_doc = {
        "id": str(uuid.uuid4()),
        "name": input.name,
        "steps": input.steps,
        "industry": input.industry,
        "status": "active",
        "assigned_leads": [],
        "stats": {"total_sent": 0, "total_opened": 0, "total_replied": 0},
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_by": user["email"]
    }
    await db.campaigns.insert_one(campaign_doc)
    campaign_doc.pop("_id", None)
    return campaign_doc

@api_router.get("/campaigns/{campaign_id}")
async def get_campaign(campaign_id: str, request: Request):
    await get_current_user(request)
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    # Get execution log
    executions = await db.campaign_executions.find({"campaign_id": campaign_id}, {"_id": 0}).sort("executed_at", -1).to_list(200)
    campaign["executions"] = executions
    return campaign

@api_router.post("/campaigns/{campaign_id}/assign")
async def assign_campaign(campaign_id: str, input: CampaignAssign, request: Request):
    user = await get_current_user(request)
    require_role(user, "manager")
    campaign = await db.campaigns.find_one({"id": campaign_id})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    for lead_id in input.lead_ids:
        lead = await db.leads.find_one({"id": lead_id}, {"_id": 0})
        if not lead:
            continue
        # Create enrollment
        enrollment = {
            "id": str(uuid.uuid4()),
            "campaign_id": campaign_id,
            "lead_id": lead_id,
            "lead_name": lead["name"],
            "lead_email": lead.get("email", ""),
            "current_step": 0,
            "status": "active",
            "enrolled_at": datetime.now(timezone.utc).isoformat(),
            "next_send_at": datetime.now(timezone.utc).isoformat(),
            "enrolled_by": user["email"]
        }
        await db.campaign_enrollments.insert_one(enrollment)
    await db.campaigns.update_one({"id": campaign_id}, {"$addToSet": {"assigned_leads": {"$each": input.lead_ids}}})
    await notifier.broadcast({"type": "campaign_assigned", "message": f"{len(input.lead_ids)} leads assigned to campaign '{campaign['name']}'", "by": user["email"]})
    return {"message": f"{len(input.lead_ids)} leads enrolled"}

@api_router.post("/campaigns/{campaign_id}/execute")
async def execute_campaign_step(campaign_id: str, request: Request):
    """Execute the next pending step for all enrolled leads."""
    user = await get_current_user(request)
    require_role(user, "manager")
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    enrollments = await db.campaign_enrollments.find({"campaign_id": campaign_id, "status": "active"}, {"_id": 0}).to_list(1000)
    sent_count = 0
    for enrollment in enrollments:
        step_idx = enrollment.get("current_step", 0)
        if step_idx >= len(campaign["steps"]):
            await db.campaign_enrollments.update_one({"id": enrollment["id"]}, {"$set": {"status": "completed"}})
            continue
        step = campaign["steps"][step_idx]
        lead = await db.leads.find_one({"id": enrollment["lead_id"]}, {"_id": 0})
        if not lead:
            continue
        # Personalize message
        message = step.get("message", "").replace("{{name}}", lead["name"].split()[0]).replace("{{company}}", lead.get("company", "")).replace("{{industry}}", lead.get("industry", ""))
        subject = step.get("subject", "").replace("{{name}}", lead["name"].split()[0]).replace("{{company}}", lead.get("company", ""))
        # Send email
        result = await send_email_sendgrid(lead.get("email", ""), subject, f"<div style='font-family:sans-serif;'><p>{message}</p><p style='color:#888;font-size:11px;'>Sent via Nextcore Agent</p></div>")
        # Track
        outreach_doc = {
            "id": str(uuid.uuid4()), "lead_id": enrollment["lead_id"], "channel": step.get("channel", "email"),
            "message": message, "subject": subject, "status": "sent",
            "sent_at": datetime.now(timezone.utc).isoformat(), "sent_by": user["email"],
            "response": None, "response_at": None, "campaign_id": campaign_id, "step": step_idx
        }
        await db.outreach.insert_one(outreach_doc)
        if step.get("channel", "email") == "email":
            await db.emails.insert_one({
                "id": str(uuid.uuid4()), "lead_id": enrollment["lead_id"],
                "subject": subject, "body": f"<p>{message}</p>", "to_email": lead.get("email", ""),
                "status": "delivered" if result["status"] == "sent" else "sent",
                "opens": 0, "clicks": 0, "replies": 0, "score": 0,
                "sent_at": datetime.now(timezone.utc).isoformat(), "sent_by": user["email"],
                "campaign_id": campaign_id
            })
        # Log execution
        await db.campaign_executions.insert_one({
            "id": str(uuid.uuid4()), "campaign_id": campaign_id, "lead_id": enrollment["lead_id"],
            "lead_name": lead["name"], "step": step_idx, "subject": subject,
            "status": result["status"], "executed_at": datetime.now(timezone.utc).isoformat()
        })
        # Advance step
        next_step = step_idx + 1
        next_day = campaign["steps"][next_step]["day"] if next_step < len(campaign["steps"]) else None
        next_send = (datetime.now(timezone.utc) + timedelta(days=next_day - step["day"])).isoformat() if next_day else None
        await db.campaign_enrollments.update_one({"id": enrollment["id"]}, {"$set": {
            "current_step": next_step,
            "status": "completed" if next_step >= len(campaign["steps"]) else "active",
            "next_send_at": next_send
        }})
        sent_count += 1
    # Update campaign stats
    await db.campaigns.update_one({"id": campaign_id}, {"$inc": {"stats.total_sent": sent_count}})
    await notifier.broadcast({"type": "campaign_executed", "message": f"Campaign '{campaign['name']}' step executed: {sent_count} emails sent", "by": user["email"]})
    return {"sent": sent_count, "campaign": campaign["name"]}

@api_router.put("/campaigns/{campaign_id}/status")
async def update_campaign_status(campaign_id: str, request: Request):
    user = await get_current_user(request)
    require_role(user, "manager")
    body = await request.json()
    new_status = body.get("status")
    if new_status not in ["active", "paused", "completed"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    await db.campaigns.update_one({"id": campaign_id}, {"$set": {"status": new_status}})
    return {"message": f"Campaign status updated to {new_status}"}

@api_router.delete("/campaigns/{campaign_id}")
async def delete_campaign(campaign_id: str, request: Request):
    user = await get_current_user(request)
    require_role(user, "manager")
    await db.campaigns.delete_one({"id": campaign_id})
    await db.campaign_enrollments.delete_many({"campaign_id": campaign_id})
    await db.campaign_executions.delete_many({"campaign_id": campaign_id})
    return {"message": "Campaign deleted"}

# ═══════════════════════════════════════════
# A/B Testing Routes
# ═══════════════════════════════════════════
@api_router.get("/ab-tests")
async def list_ab_tests(request: Request):
    await get_current_user(request)
    tests = await db.ab_tests.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return tests

@api_router.post("/ab-tests")
async def create_ab_test(input: ABTestCreate, request: Request):
    user = await get_current_user(request)
    require_role(user, "manager")
    # Split leads 50/50
    lead_ids = input.lead_ids
    random.shuffle(lead_ids)
    mid = len(lead_ids) // 2
    group_a = lead_ids[:mid] if mid > 0 else lead_ids[:1]
    group_b = lead_ids[mid:] if mid > 0 else lead_ids[1:]
    test_doc = {
        "id": str(uuid.uuid4()),
        "name": input.name,
        "variant_a": {**input.variant_a, "lead_ids": group_a, "sent": 0, "opens": 0, "clicks": 0, "replies": 0},
        "variant_b": {**input.variant_b, "lead_ids": group_b, "sent": 0, "opens": 0, "clicks": 0, "replies": 0},
        "channel": input.channel,
        "winner_metric": input.winner_metric,
        "status": "draft",
        "winner": None,
        "total_leads": len(lead_ids),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_by": user["email"]
    }
    await db.ab_tests.insert_one(test_doc)
    test_doc.pop("_id", None)
    return test_doc

@api_router.get("/ab-tests/{test_id}")
async def get_ab_test(test_id: str, request: Request):
    await get_current_user(request)
    test = await db.ab_tests.find_one({"id": test_id}, {"_id": 0})
    if not test:
        raise HTTPException(status_code=404, detail="A/B test not found")
    return test

@api_router.post("/ab-tests/{test_id}/send")
async def send_ab_test(test_id: str, request: Request):
    """Send both variants to their respective lead groups."""
    user = await get_current_user(request)
    require_role(user, "manager")
    test = await db.ab_tests.find_one({"id": test_id}, {"_id": 0})
    if not test:
        raise HTTPException(status_code=404, detail="A/B test not found")
    sent_a, sent_b = 0, 0
    for variant_key in ["variant_a", "variant_b"]:
        variant = test[variant_key]
        for lead_id in variant.get("lead_ids", []):
            lead = await db.leads.find_one({"id": lead_id}, {"_id": 0})
            if not lead:
                continue
            subject = variant.get("subject", "No Subject").replace("{{name}}", lead["name"].split()[0]).replace("{{company}}", lead.get("company", ""))
            message = variant.get("message", "").replace("{{name}}", lead["name"].split()[0]).replace("{{company}}", lead.get("company", ""))
            result = await send_email_sendgrid(lead.get("email", ""), subject, f"<div style='font-family:sans-serif;'><p>{message}</p></div>")
            # Track outreach
            await db.outreach.insert_one({
                "id": str(uuid.uuid4()), "lead_id": lead_id, "channel": test.get("channel", "email"),
                "message": message, "subject": subject, "status": "sent",
                "sent_at": datetime.now(timezone.utc).isoformat(), "sent_by": user["email"],
                "response": None, "response_at": None, "ab_test_id": test_id, "variant": variant_key
            })
            # Track email
            email_id = str(uuid.uuid4())
            await db.emails.insert_one({
                "id": email_id, "lead_id": lead_id, "subject": subject,
                "body": f"<p>{message}</p>", "to_email": lead.get("email", ""),
                "status": "delivered" if result["status"] == "sent" else "sent",
                "opens": 0, "clicks": 0, "replies": 0, "score": 0,
                "sent_at": datetime.now(timezone.utc).isoformat(), "sent_by": user["email"],
                "ab_test_id": test_id, "variant": variant_key
            })
            if variant_key == "variant_a":
                sent_a += 1
            else:
                sent_b += 1
    # Update stats
    await db.ab_tests.update_one({"id": test_id}, {"$set": {
        "status": "running",
        "variant_a.sent": sent_a,
        "variant_b.sent": sent_b,
        "sent_at": datetime.now(timezone.utc).isoformat()
    }})
    await notifier.broadcast({"type": "ab_test_sent", "message": f"A/B test '{test['name']}' sent: {sent_a} variant A, {sent_b} variant B", "by": user["email"]})
    return {"sent_a": sent_a, "sent_b": sent_b}

@api_router.post("/ab-tests/{test_id}/refresh-stats")
async def refresh_ab_stats(test_id: str, request: Request):
    """Refresh A/B test stats from email tracking data and auto-select winner."""
    await get_current_user(request)
    test = await db.ab_tests.find_one({"id": test_id}, {"_id": 0})
    if not test:
        raise HTTPException(status_code=404, detail="A/B test not found")
    for variant_key in ["variant_a", "variant_b"]:
        emails = await db.emails.find({"ab_test_id": test_id, "variant": variant_key}, {"_id": 0}).to_list(1000)
        opens = sum(e.get("opens", 0) for e in emails)
        clicks = sum(e.get("clicks", 0) for e in emails)
        replies = sum(e.get("replies", 0) for e in emails)
        sent = len(emails)
        await db.ab_tests.update_one({"id": test_id}, {"$set": {
            f"{variant_key}.sent": sent, f"{variant_key}.opens": opens,
            f"{variant_key}.clicks": clicks, f"{variant_key}.replies": replies
        }})
    # Re-fetch and determine winner
    test = await db.ab_tests.find_one({"id": test_id}, {"_id": 0})
    metric = test.get("winner_metric", "open_rate")
    a_sent = max(test["variant_a"].get("sent", 0), 1)
    b_sent = max(test["variant_b"].get("sent", 0), 1)
    if metric == "open_rate":
        a_score = test["variant_a"].get("opens", 0) / a_sent
        b_score = test["variant_b"].get("opens", 0) / b_sent
    else:
        a_score = test["variant_a"].get("clicks", 0) / a_sent
        b_score = test["variant_b"].get("clicks", 0) / b_sent
    winner = None
    if a_score > b_score:
        winner = "variant_a"
    elif b_score > a_score:
        winner = "variant_b"
    else:
        winner = "tie"
    await db.ab_tests.update_one({"id": test_id}, {"$set": {"winner": winner, "status": "completed" if winner != "tie" else "running"}})
    return {"winner": winner, "variant_a_score": round(a_score * 100, 1), "variant_b_score": round(b_score * 100, 1)}

@api_router.delete("/ab-tests/{test_id}")
async def delete_ab_test(test_id: str, request: Request):
    user = await get_current_user(request)
    require_role(user, "manager")
    await db.ab_tests.delete_one({"id": test_id})
    return {"message": "A/B test deleted"}

# ═══════════════════════════════════════════
# Activity Feed / Audit Log
# ═══════════════════════════════════════════
async def log_activity(user_email: str, action: str, entity_type: str, entity_name: str, details: str = ""):
    """Log an activity to the audit trail."""
    doc = {
        "id": str(uuid.uuid4()),
        "user_email": user_email,
        "action": action,
        "entity_type": entity_type,
        "entity_name": entity_name,
        "details": details,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    await db.activity_log.insert_one(doc)
    return doc

@api_router.get("/activity")
async def get_activity_feed(request: Request, limit: int = 50, entity_type: Optional[str] = None):
    await get_current_user(request)
    query = {}
    if entity_type:
        query["entity_type"] = entity_type
    activities = await db.activity_log.find(query, {"_id": 0}).sort("timestamp", -1).to_list(limit)
    return activities

@api_router.get("/activity/stats")
async def get_activity_stats(request: Request):
    await get_current_user(request)
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    week_start = (now - timedelta(days=7)).isoformat()
    total = await db.activity_log.count_documents({})
    today = await db.activity_log.count_documents({"timestamp": {"$gte": today_start}})
    this_week = await db.activity_log.count_documents({"timestamp": {"$gte": week_start}})
    # Top actors
    pipeline = [
        {"$group": {"_id": "$user_email", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 5}
    ]
    top_users = await db.activity_log.aggregate(pipeline).to_list(5)
    # Action breakdown
    action_pipeline = [
        {"$group": {"_id": "$action", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    action_breakdown = await db.activity_log.aggregate(action_pipeline).to_list(20)
    return {
        "total": total, "today": today, "this_week": this_week,
        "top_users": [{"email": u["_id"], "count": u["count"]} for u in top_users],
        "action_breakdown": [{"action": a["_id"], "count": a["count"]} for a in action_breakdown]
    }

# ═══════════════════════════════════════════
# Smart Send-Time Optimization
# ═══════════════════════════════════════════
@api_router.get("/send-time/analysis")
async def get_send_time_analysis(request: Request):
    """Analyze email tracking data to find optimal send times."""
    await get_current_user(request)
    emails = await db.emails.find({}, {"_id": 0}).to_list(5000)
    # Analyze by hour of day
    hour_stats = {}
    for h in range(24):
        hour_stats[h] = {"sent": 0, "opens": 0, "clicks": 0, "replies": 0}
    for email in emails:
        try:
            sent_time = datetime.fromisoformat(email.get("sent_at", ""))
            hour = sent_time.hour
            hour_stats[hour]["sent"] += 1
            hour_stats[hour]["opens"] += email.get("opens", 0)
            hour_stats[hour]["clicks"] += email.get("clicks", 0)
            hour_stats[hour]["replies"] += email.get("replies", 0)
        except Exception:
            pass
    # Calculate rates and find best times
    hour_data = []
    for h, stats in hour_stats.items():
        sent = max(stats["sent"], 1)
        open_rate = round(stats["opens"] / sent * 100, 1)
        click_rate = round(stats["clicks"] / sent * 100, 1)
        reply_rate = round(stats["replies"] / sent * 100, 1)
        score = round(open_rate * 0.4 + click_rate * 0.35 + reply_rate * 0.25, 1)
        hour_data.append({"hour": h, "label": f"{h:02d}:00", "sent": stats["sent"], "opens": stats["opens"], "clicks": stats["clicks"], "replies": stats["replies"], "open_rate": open_rate, "click_rate": click_rate, "reply_rate": reply_rate, "engagement_score": score})
    # Sort by score
    best_hours = sorted(hour_data, key=lambda x: x["engagement_score"], reverse=True)
    # Day of week analysis
    day_stats = {}
    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    for d in range(7):
        day_stats[d] = {"sent": 0, "opens": 0, "clicks": 0}
    for email in emails:
        try:
            sent_time = datetime.fromisoformat(email.get("sent_at", ""))
            day = sent_time.weekday()
            day_stats[day]["sent"] += 1
            day_stats[day]["opens"] += email.get("opens", 0)
            day_stats[day]["clicks"] += email.get("clicks", 0)
        except Exception:
            pass
    day_data = []
    for d in range(7):
        sent = max(day_stats[d]["sent"], 1)
        day_data.append({"day": d, "name": day_names[d], "sent": day_stats[d]["sent"], "open_rate": round(day_stats[d]["opens"] / sent * 100, 1), "click_rate": round(day_stats[d]["clicks"] / sent * 100, 1)})
    # Recommendations
    top3_hours = best_hours[:3]
    best_days = sorted(day_data, key=lambda x: x["open_rate"], reverse=True)[:3]
    recommendations = []
    if top3_hours:
        recommendations.append(f"Best send times: {', '.join(h['label'] for h in top3_hours)}")
    if best_days:
        recommendations.append(f"Best days: {', '.join(d['name'] for d in best_days)}")
    if len(emails) < 20:
        recommendations.append("More email data needed for accurate predictions (currently only " + str(len(emails)) + " emails)")
    return {
        "total_emails_analyzed": len(emails),
        "hourly_data": hour_data,
        "daily_data": day_data,
        "best_hours": top3_hours[:5],
        "best_days": best_days,
        "recommendations": recommendations
    }

@api_router.get("/send-time/lead/{lead_id}")
async def get_lead_send_time(lead_id: str, request: Request):
    """Get personalized send time recommendation for a specific lead."""
    await get_current_user(request)
    emails = await db.emails.find({"lead_id": lead_id}, {"_id": 0}).to_list(100)
    if not emails:
        return {"recommendation": "No email history for this lead. Use global best times.", "best_hour": 9, "best_day": "Tuesday"}
    # Find when this lead engages
    engaged_hours = []
    for email in emails:
        if email.get("opens", 0) > 0 or email.get("clicks", 0) > 0:
            try:
                sent_time = datetime.fromisoformat(email.get("sent_at", ""))
                engaged_hours.append(sent_time.hour)
            except Exception:
                pass
    if engaged_hours:
        from collections import Counter
        most_common = Counter(engaged_hours).most_common(1)[0]
        return {"recommendation": f"This lead engages most at {most_common[0]:02d}:00", "best_hour": most_common[0], "best_day": "Based on engagement history", "engaged_hours": engaged_hours}
    return {"recommendation": "Lead has not engaged yet. Try sending at 09:00 or 14:00.", "best_hour": 9, "best_day": "Tuesday"}

# ═══════════════════════════════════════════
# Advanced Reporting / Dashboard Export to PDF
# ═══════════════════════════════════════════
@api_router.post("/reports/generate")
async def generate_report_pdf(request: Request):
    """Generate a comprehensive analytics dashboard report as PDF."""
    user = await get_current_user(request)
    body = await request.json()
    report_type = body.get("type", "overview")  # overview, leads, campaigns, outreach
    # Gather data
    total_leads = await db.leads.count_documents({})
    total_outreach = await db.outreach.count_documents({})
    total_emails = await db.emails.count_documents({})
    converted = await db.leads.count_documents({"status": "converted"})
    qualified = await db.leads.count_documents({"status": "qualified"})
    total_campaigns = await db.campaigns.count_documents({})
    total_ab_tests = await db.ab_tests.count_documents({})
    conversion_rate = round((converted / max(total_leads, 1)) * 100, 1)
    # Channel stats
    channel_data = []
    for ch in ["email", "linkedin", "whatsapp", "phone"]:
        sent = await db.outreach.count_documents({"channel": ch})
        responded = await db.outreach.count_documents({"channel": ch, "response": {"$ne": None}})
        rate = round((responded / max(sent, 1)) * 100, 1)
        channel_data.append({"channel": ch, "sent": sent, "response_rate": rate})
    # Industry stats
    industries = await db.leads.aggregate([
        {"$group": {"_id": "$industry", "count": {"$sum": 1}, "converted": {"$sum": {"$cond": [{"$eq": ["$status", "converted"]}, 1, 0]}}}},
        {"$project": {"name": "$_id", "count": 1, "converted": 1, "_id": 0}}
    ]).to_list(20)
    # Top leads
    top_leads = await db.leads.find({}, {"_id": 0}).sort("score", -1).to_list(10)
    # Generate PDF
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.colors import HexColor
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.enums import TA_CENTER
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch, leftMargin=0.75*inch, rightMargin=0.75*inch)
    styles = getSampleStyleSheet()
    gold = HexColor('#d4a843')
    dark = HexColor('#1a1a2e')
    title_s = ParagraphStyle('T', parent=styles['Title'], fontSize=22, textColor=dark, spaceAfter=4, fontName='Helvetica-Bold')
    sub_s = ParagraphStyle('S', parent=styles['Normal'], fontSize=11, textColor=HexColor('#555577'), spaceAfter=16)
    h2_s = ParagraphStyle('H2', parent=styles['Heading2'], fontSize=15, textColor=dark, spaceBefore=16, spaceAfter=8, fontName='Helvetica-Bold')
    body_s = ParagraphStyle('B', parent=styles['Normal'], fontSize=10, textColor=HexColor('#333344'), leading=14)
    elements = []
    # Header
    hd = [['NEXTCORE AGENT', f'ANALYTICS REPORT - {report_type.upper()}']]
    ht = Table(hd, colWidths=[3.5*inch, 3.5*inch])
    ht.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), dark), ('TEXTCOLOR', (0,0), (0,0), gold), ('TEXTCOLOR', (1,0), (1,0), HexColor('#e8edf5')), ('FONTNAME', (0,0), (0,0), 'Helvetica-Bold'), ('FONTSIZE', (0,0), (0,0), 14), ('FONTSIZE', (1,0), (1,0), 10), ('ALIGN', (1,0), (1,0), 'RIGHT'), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('TOPPADDING', (0,0), (-1,-1), 12), ('BOTTOMPADDING', (0,0), (-1,-1), 12), ('LEFTPADDING', (0,0), (0,0), 15), ('RIGHTPADDING', (1,0), (1,0), 15)]))
    elements.append(ht)
    elements.append(Spacer(1, 15))
    elements.append(Paragraph(f"Nextcore Agent - Dashboard Report", title_s))
    elements.append(Paragraph(f"Generated on {datetime.now(timezone.utc).strftime('%B %d, %Y at %H:%M UTC')} by {user['email']}", sub_s))
    # KPI Section
    elements.append(Paragraph("Key Performance Indicators", h2_s))
    kpi = [['Metric', 'Value'], ['Total Leads', str(total_leads)], ['Total Outreach', str(total_outreach)], ['Emails Sent', str(total_emails)], ['Converted Leads', str(converted)], ['Qualified Leads', str(qualified)], ['Conversion Rate', f'{conversion_rate}%'], ['Active Campaigns', str(total_campaigns)], ['A/B Tests', str(total_ab_tests)]]
    kt = Table(kpi, colWidths=[3.5*inch, 3.5*inch])
    kt.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), gold), ('TEXTCOLOR', (0,0), (-1,0), dark), ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'), ('FONTSIZE', (0,0), (-1,-1), 10), ('GRID', (0,0), (-1,-1), 0.5, HexColor('#ddddee')), ('ROWBACKGROUNDS', (0,1), (-1,-1), [HexColor('#ffffff'), HexColor('#f8f8fc')]), ('TOPPADDING', (0,0), (-1,-1), 7), ('BOTTOMPADDING', (0,0), (-1,-1), 7)]))
    elements.append(kt)
    elements.append(Spacer(1, 12))
    # Channel Performance
    elements.append(Paragraph("Channel Performance", h2_s))
    ch_data = [['Channel', 'Sent', 'Response Rate']] + [[c["channel"].capitalize(), str(c["sent"]), f'{c["response_rate"]}%'] for c in channel_data]
    ct = Table(ch_data, colWidths=[2.3*inch, 2.3*inch, 2.3*inch])
    ct.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), dark), ('TEXTCOLOR', (0,0), (-1,0), HexColor('#ffffff')), ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'), ('FONTSIZE', (0,0), (-1,-1), 10), ('ALIGN', (1,0), (-1,-1), 'CENTER'), ('GRID', (0,0), (-1,-1), 0.5, HexColor('#ddddee')), ('TOPPADDING', (0,0), (-1,-1), 7), ('BOTTOMPADDING', (0,0), (-1,-1), 7)]))
    elements.append(ct)
    elements.append(Spacer(1, 12))
    # Industry Breakdown
    if industries:
        elements.append(Paragraph("Industry Breakdown", h2_s))
        ind_data = [['Industry', 'Leads', 'Converted']] + [[i["name"], str(i["count"]), str(i["converted"])] for i in industries]
        it = Table(ind_data, colWidths=[2.3*inch, 2.3*inch, 2.3*inch])
        it.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), dark), ('TEXTCOLOR', (0,0), (-1,0), HexColor('#ffffff')), ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'), ('FONTSIZE', (0,0), (-1,-1), 10), ('ALIGN', (1,0), (-1,-1), 'CENTER'), ('GRID', (0,0), (-1,-1), 0.5, HexColor('#ddddee')), ('TOPPADDING', (0,0), (-1,-1), 7), ('BOTTOMPADDING', (0,0), (-1,-1), 7)]))
        elements.append(it)
        elements.append(Spacer(1, 12))
    # Top Leads
    elements.append(Paragraph("Top 10 Leads by Score", h2_s))
    tl_data = [['Name', 'Company', 'Industry', 'Score', 'Status']] + [[l["name"], l["company"], l["industry"], str(l["score"]), l["status"]] for l in top_leads]
    tlt = Table(tl_data, colWidths=[1.5*inch, 1.5*inch, 1.3*inch, 1*inch, 1.2*inch])
    tlt.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), gold), ('TEXTCOLOR', (0,0), (-1,0), dark), ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'), ('FONTSIZE', (0,0), (-1,-1), 9), ('GRID', (0,0), (-1,-1), 0.5, HexColor('#ddddee')), ('ROWBACKGROUNDS', (0,1), (-1,-1), [HexColor('#ffffff'), HexColor('#f8f8fc')]), ('TOPPADDING', (0,0), (-1,-1), 6), ('BOTTOMPADDING', (0,0), (-1,-1), 6)]))
    elements.append(tlt)
    # Footer
    elements.append(Spacer(1, 25))
    ft = Table([['Nextcore Agent - Multi-channel Outreach & Analytics Platform']], colWidths=[7*inch])
    ft.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), HexColor('#f0f0f5')), ('TEXTCOLOR', (0,0), (-1,-1), HexColor('#777799')), ('FONTSIZE', (0,0), (-1,-1), 8), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('TOPPADDING', (0,0), (-1,-1), 8), ('BOTTOMPADDING', (0,0), (-1,-1), 8)]))
    elements.append(ft)
    doc.build(elements)
    buffer.seek(0)
    pdf_bytes = buffer.getvalue()
    # Store record
    report_id = str(uuid.uuid4())
    report_filename = f"report_{report_id}.pdf"
    (PDF_DIR / report_filename).write_bytes(pdf_bytes)
    report_doc = {"id": report_id, "name": f"Analytics Report - {report_type.capitalize()}", "type": "report", "status": "ready", "pages": 1, "size_kb": round(len(pdf_bytes)/1024, 1), "filename": report_filename, "created_at": datetime.now(timezone.utc).isoformat(), "created_by": user["email"], "tags": ["analytics", "report", report_type], "lead_name": "", "company": "", "industry": ""}
    await db.pdfs.insert_one(report_doc)
    report_doc.pop("_id", None)
    await log_activity(user["email"], "generated_report", "report", f"Analytics Report - {report_type}", f"PDF report with {total_leads} leads, {total_outreach} outreach")
    return StreamingResponse(io.BytesIO(pdf_bytes), media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=nextcore_report_{report_type}.pdf"})

# ═══════════════════════════════════════════
# Workspace / Multi-Tenant Routes
# ═══════════════════════════════════════════
@api_router.get("/workspaces")
async def list_workspaces(request: Request):
    user = await get_current_user(request)
    # Return workspaces where user is a member
    workspaces = await db.workspaces.find({"members.user_id": user["_id"]}, {"_id": 0}).to_list(100)
    return workspaces

@api_router.post("/workspaces")
async def create_workspace(input: WorkspaceCreate, request: Request):
    user = await get_current_user(request)
    ws_doc = {
        "id": str(uuid.uuid4()),
        "name": input.name,
        "description": input.description,
        "owner_id": user["_id"],
        "owner_email": user["email"],
        "members": [{"user_id": user["_id"], "email": user["email"], "name": user.get("name", ""), "role": "owner", "joined_at": datetime.now(timezone.utc).isoformat()}],
        "stats": {"leads": 0, "campaigns": 0, "outreach": 0},
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.workspaces.insert_one(ws_doc)
    ws_doc.pop("_id", None)
    # Set user's active workspace
    await db.users.update_one({"_id": ObjectId(user["_id"])}, {"$set": {"active_workspace": ws_doc["id"]}})
    return ws_doc

@api_router.get("/workspaces/{ws_id}")
async def get_workspace(ws_id: str, request: Request):
    user = await get_current_user(request)
    ws = await db.workspaces.find_one({"id": ws_id, "members.user_id": user["_id"]}, {"_id": 0})
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found or access denied")
    # Compute live stats
    ws["stats"] = {
        "leads": await db.leads.count_documents({"workspace_id": ws_id}),
        "campaigns": await db.campaigns.count_documents({"workspace_id": ws_id}),
        "outreach": await db.outreach.count_documents({"workspace_id": ws_id}),
        "members": len(ws.get("members", []))
    }
    return ws

@api_router.post("/workspaces/{ws_id}/invite")
async def invite_to_workspace(ws_id: str, input: WorkspaceInvite, request: Request):
    user = await get_current_user(request)
    ws = await db.workspaces.find_one({"id": ws_id})
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    # Check if user is owner or admin
    is_owner = ws["owner_id"] == user["_id"]
    member_entry = next((m for m in ws.get("members", []) if m["user_id"] == user["_id"]), None)
    if not is_owner and (not member_entry or member_entry.get("role") not in ["owner", "admin"]):
        raise HTTPException(status_code=403, detail="Only workspace owners/admins can invite")
    # Check if already member
    for m in ws.get("members", []):
        if m["email"] == input.email:
            raise HTTPException(status_code=400, detail="User already a member")
    # Find user by email
    invitee = await db.users.find_one({"email": input.email.lower().strip()})
    if not invitee:
        raise HTTPException(status_code=404, detail="User not found. They must register first.")
    new_member = {"user_id": str(invitee["_id"]), "email": invitee["email"], "name": invitee.get("name", ""), "role": input.role, "joined_at": datetime.now(timezone.utc).isoformat()}
    await db.workspaces.update_one({"id": ws_id}, {"$push": {"members": new_member}})
    await notifier.broadcast({"type": "workspace_invite", "message": f"{invitee.get('name', invitee['email'])} was invited to workspace '{ws['name']}'", "by": user["email"]})
    return {"message": f"Invited {input.email} as {input.role}"}

@api_router.delete("/workspaces/{ws_id}/members/{member_id}")
async def remove_workspace_member(ws_id: str, member_id: str, request: Request):
    user = await get_current_user(request)
    ws = await db.workspaces.find_one({"id": ws_id})
    if not ws or ws["owner_id"] != user["_id"]:
        raise HTTPException(status_code=403, detail="Only workspace owner can remove members")
    if member_id == user["_id"]:
        raise HTTPException(status_code=400, detail="Cannot remove yourself")
    await db.workspaces.update_one({"id": ws_id}, {"$pull": {"members": {"user_id": member_id}}})
    return {"message": "Member removed"}

@api_router.put("/workspaces/{ws_id}/members/{member_id}/role")
async def update_workspace_member_role(ws_id: str, member_id: str, request: Request):
    user = await get_current_user(request)
    body = await request.json()
    new_role = body.get("role")
    if new_role not in ["admin", "manager", "user"]:
        raise HTTPException(status_code=400, detail="Invalid role")
    ws = await db.workspaces.find_one({"id": ws_id})
    if not ws or ws["owner_id"] != user["_id"]:
        raise HTTPException(status_code=403, detail="Only workspace owner can change roles")
    await db.workspaces.update_one({"id": ws_id, "members.user_id": member_id}, {"$set": {"members.$.role": new_role}})
    return {"message": f"Role updated to {new_role}"}

@api_router.put("/workspaces/{ws_id}")
async def update_workspace(ws_id: str, request: Request):
    user = await get_current_user(request)
    ws = await db.workspaces.find_one({"id": ws_id})
    if not ws or ws["owner_id"] != user["_id"]:
        raise HTTPException(status_code=403, detail="Only owner can edit workspace")
    body = await request.json()
    updates = {}
    if "name" in body:
        updates["name"] = body["name"]
    if "description" in body:
        updates["description"] = body["description"]
    if updates:
        await db.workspaces.update_one({"id": ws_id}, {"$set": updates})
    return {"message": "Workspace updated"}

@api_router.delete("/workspaces/{ws_id}")
async def delete_workspace(ws_id: str, request: Request):
    user = await get_current_user(request)
    ws = await db.workspaces.find_one({"id": ws_id})
    if not ws or ws["owner_id"] != user["_id"]:
        raise HTTPException(status_code=403, detail="Only owner can delete workspace")
    await db.workspaces.delete_one({"id": ws_id})
    return {"message": "Workspace deleted"}

@api_router.post("/workspaces/{ws_id}/switch")
async def switch_workspace(ws_id: str, request: Request):
    user = await get_current_user(request)
    ws = await db.workspaces.find_one({"id": ws_id, "members.user_id": user["_id"]})
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found or access denied")
    await db.users.update_one({"_id": ObjectId(user["_id"])}, {"$set": {"active_workspace": ws_id}})
    return {"message": f"Switched to workspace '{ws['name']}'", "workspace_id": ws_id}

# ═══════════════════════════════════════════
# Campaign Scheduler (Background Task)
# ═══════════════════════════════════════════
scheduler_running = False

async def campaign_scheduler():
    """Background task that auto-executes campaign steps when next_send_at has passed."""
    global scheduler_running
    scheduler_running = True
    logger.info("Campaign scheduler started")
    while scheduler_running:
        try:
            now = datetime.now(timezone.utc).isoformat()
            # Find enrollments ready to execute
            pending = await db.campaign_enrollments.find({
                "status": "active",
                "next_send_at": {"$lte": now}
            }, {"_id": 0}).to_list(100)

            for enrollment in pending:
                campaign = await db.campaigns.find_one({"id": enrollment["campaign_id"]}, {"_id": 0})
                if not campaign or campaign.get("status") != "active":
                    continue
                step_idx = enrollment.get("current_step", 0)
                if step_idx >= len(campaign.get("steps", [])):
                    await db.campaign_enrollments.update_one({"id": enrollment["id"]}, {"$set": {"status": "completed"}})
                    continue
                step = campaign["steps"][step_idx]
                lead = await db.leads.find_one({"id": enrollment["lead_id"]}, {"_id": 0})
                if not lead:
                    continue
                # Personalize
                message = step.get("message", "").replace("{{name}}", lead["name"].split()[0]).replace("{{company}}", lead.get("company", "")).replace("{{industry}}", lead.get("industry", ""))
                subject = step.get("subject", "").replace("{{name}}", lead["name"].split()[0]).replace("{{company}}", lead.get("company", ""))
                # Send
                result = await send_email_sendgrid(lead.get("email", ""), subject, f"<div style='font-family:sans-serif;'><p>{message}</p><p style='color:#888;font-size:11px;'>Sent via Nextcore Agent</p></div>")
                # Track outreach
                await db.outreach.insert_one({
                    "id": str(uuid.uuid4()), "lead_id": enrollment["lead_id"], "channel": step.get("channel", "email"),
                    "message": message, "subject": subject, "status": "sent",
                    "sent_at": datetime.now(timezone.utc).isoformat(), "sent_by": "scheduler",
                    "response": None, "response_at": None, "campaign_id": enrollment["campaign_id"], "step": step_idx
                })
                if step.get("channel", "email") == "email":
                    await db.emails.insert_one({
                        "id": str(uuid.uuid4()), "lead_id": enrollment["lead_id"],
                        "subject": subject, "body": f"<p>{message}</p>", "to_email": lead.get("email", ""),
                        "status": "delivered" if result["status"] == "sent" else "sent",
                        "opens": 0, "clicks": 0, "replies": 0, "score": 0,
                        "sent_at": datetime.now(timezone.utc).isoformat(), "sent_by": "scheduler",
                        "campaign_id": enrollment["campaign_id"]
                    })
                # Log
                await db.campaign_executions.insert_one({
                    "id": str(uuid.uuid4()), "campaign_id": enrollment["campaign_id"],
                    "lead_id": enrollment["lead_id"], "lead_name": lead["name"],
                    "step": step_idx, "subject": subject, "status": result["status"],
                    "executed_at": datetime.now(timezone.utc).isoformat(), "auto": True
                })
                # Advance
                next_step = step_idx + 1
                next_day = campaign["steps"][next_step]["day"] if next_step < len(campaign["steps"]) else None
                next_send = (datetime.now(timezone.utc) + timedelta(days=next_day - step["day"])).isoformat() if next_day else None
                await db.campaign_enrollments.update_one({"id": enrollment["id"]}, {"$set": {
                    "current_step": next_step,
                    "status": "completed" if next_step >= len(campaign["steps"]) else "active",
                    "next_send_at": next_send
                }})
                await db.campaigns.update_one({"id": enrollment["campaign_id"]}, {"$inc": {"stats.total_sent": 1}})
                logger.info(f"[SCHEDULER] Auto-sent step {step_idx} to {lead['name']} for campaign '{campaign['name']}'")
                await notifier.broadcast({"type": "campaign_auto", "message": f"Auto-sent: Step {step_idx+1} to {lead['name']}", "campaign": campaign["name"], "auto": True})
        except Exception as e:
            logger.error(f"Scheduler error: {e}")
        await asyncio.sleep(60)  # Check every minute

@api_router.get("/scheduler/status")
async def get_scheduler_status(request: Request):
    await get_current_user(request)
    pending = await db.campaign_enrollments.count_documents({"status": "active"})
    active_campaigns = await db.campaigns.count_documents({"status": "active"})
    return {"running": scheduler_running, "pending_enrollments": pending, "active_campaigns": active_campaigns}

# ═══════════════════════════════════════════
# Seed Data
# ═══════════════════════════════════════════
SEED_LEADS = [
    {"name": "Sarah Chen", "email": "sarah.chen@proptech.io", "company": "PropTech Ventures", "industry": "Real Estate", "phone": "+1-555-0101", "linkedin_url": "linkedin.com/in/sarah-chen", "status": "contacted", "score": 35},
    {"name": "Marcus Webb", "email": "marcus@cloudstack.dev", "company": "CloudStack Dev", "industry": "Software B2B", "phone": "+1-555-0102", "linkedin_url": "linkedin.com/in/marcus-webb", "status": "new", "score": 11},
    {"name": "Dr. Aisha Patel", "email": "aisha.patel@medcore.health", "company": "MedCore Health", "industry": "Healthcare", "phone": "+1-555-0103", "linkedin_url": "linkedin.com/in/aisha-patel", "status": "engaged", "score": 24},
    {"name": "James Rodriguez", "email": "j.rodriguez@swiftlog.co", "company": "SwiftLog Logistics", "industry": "Logistics", "phone": "+1-555-0104", "linkedin_url": "linkedin.com/in/james-rodriguez", "status": "qualified", "score": 75},
    {"name": "Emma Blackwood", "email": "emma@adnova.io", "company": "AdNova Media", "industry": "Ad Tech", "phone": "+1-555-0105", "linkedin_url": "linkedin.com/in/emma-blackwood", "status": "converted", "score": 91},
    {"name": "Prof. Lin Zhang", "email": "lin.zhang@learnx.edu", "company": "LearnX Academy", "industry": "E-Learning", "phone": "+1-555-0106", "linkedin_url": "linkedin.com/in/lin-zhang", "status": "lost", "score": 81},
    {"name": "Robert Kim", "email": "rkim@realtyhub.com", "company": "Realty Hub", "industry": "Real Estate", "phone": "+1-555-0107", "linkedin_url": "linkedin.com/in/robert-kim", "status": "new", "score": 15},
    {"name": "Nina Volkov", "email": "nina@saasflow.io", "company": "SaaSFlow", "industry": "Software B2B", "phone": "+1-555-0108", "linkedin_url": "linkedin.com/in/nina-volkov", "status": "contacted", "score": 22},
    {"name": "Dr. Kwame Asante", "email": "k.asante@healthbridge.org", "company": "HealthBridge", "industry": "Healthcare", "phone": "+1-555-0109", "linkedin_url": "linkedin.com/in/kwame-asante", "status": "engaged", "score": 22},
    {"name": "Lisa Tanaka", "email": "lisa.tanaka@freightwise.com", "company": "FreightWise", "industry": "Logistics", "phone": "+1-555-0110", "linkedin_url": "linkedin.com/in/lisa-tanaka", "status": "qualified", "score": 95},
    {"name": "Ahmed Hassan", "email": "ahmed@clickmatrix.io", "company": "ClickMatrix", "industry": "Ad Tech", "phone": "+1-555-0111", "linkedin_url": "linkedin.com/in/ahmed-hassan", "status": "converted", "score": 19},
    {"name": "Sofia Reyes", "email": "sofia@edupulse.com", "company": "EduPulse", "industry": "E-Learning", "phone": "+1-555-0112", "linkedin_url": "linkedin.com/in/sofia-reyes", "status": "lost", "score": 97},
    {"name": "David Park", "email": "david@urbanprop.com", "company": "Urban Properties", "industry": "Real Estate", "phone": "+1-555-0113", "linkedin_url": "linkedin.com/in/david-park", "status": "new", "score": 52},
    {"name": "Rachel Green", "email": "rachel@devstack.io", "company": "DevStack Inc", "industry": "Software B2B", "phone": "+1-555-0114", "linkedin_url": "linkedin.com/in/rachel-green", "status": "contacted", "score": 75},
    {"name": "Omar Farouk", "email": "omar@medsync.com", "company": "MedSync", "industry": "Healthcare", "phone": "+1-555-0115", "linkedin_url": "linkedin.com/in/omar-farouk", "status": "engaged", "score": 99},
    {"name": "Maya Johansson", "email": "maya@translink.se", "company": "TransLink Nordic", "industry": "Logistics", "phone": "+1-555-0116", "linkedin_url": "linkedin.com/in/maya-johansson", "status": "qualified", "score": 10},
    {"name": "Tyler Brooks", "email": "tyler@adgenius.com", "company": "AdGenius", "industry": "Ad Tech", "phone": "+1-555-0117", "linkedin_url": "linkedin.com/in/tyler-brooks", "status": "converted", "score": 65},
    {"name": "Prof. Ana Costa", "email": "ana.costa@skillforge.edu", "company": "SkillForge", "industry": "E-Learning", "phone": "+1-555-0118", "linkedin_url": "linkedin.com/in/ana-costa", "status": "lost", "score": 91},
    {"name": "Test Lead 1", "email": "test1@testcorp.com", "company": "TestCorp", "industry": "Software B2B", "phone": "+1-555-0119", "linkedin_url": "", "status": "new", "score": 50},
    {"name": "Test Lead 2", "email": "test2@healthorg.com", "company": "HealthOrg", "industry": "Healthcare", "phone": "+1-555-0120", "linkedin_url": "", "status": "contacted", "score": 75},
    {"name": "David Park Jr", "email": "david.jr@urbanprop.com", "company": "Urban Properties", "industry": "Real Estate", "phone": "+1-555-0121", "linkedin_url": "", "status": "new", "score": 30},
    {"name": "Elena Voss", "email": "elena@techflow.io", "company": "TechFlow", "industry": "Software B2B", "phone": "+1-555-0122", "linkedin_url": "", "status": "contacted", "score": 45}
]

async def seed_data():
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@nextcore.com")
    admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
    existing = await db.users.find_one({"email": admin_email})
    if not existing:
        await db.users.insert_one({"email": admin_email, "password_hash": hash_password(admin_password), "name": "Admin", "role": "admin", "created_at": datetime.now(timezone.utc)})
    elif not verify_password(admin_password, existing["password_hash"]):
        await db.users.update_one({"email": admin_email}, {"$set": {"password_hash": hash_password(admin_password)}})

    existing_leads = await db.leads.count_documents({})
    if existing_leads == 0:
        for ld in SEED_LEADS:
            doc = {**ld, "id": str(uuid.uuid4()), "created_at": (datetime.now(timezone.utc) - timedelta(days=random.randint(1, 45))).isoformat(), "created_by": admin_email, "outreach_history": [], "email_tracking": {"status": "none", "opens": 0, "clicks": 0, "replies": 0}}
            await db.leads.insert_one(doc)
        logger.info("Seeded 22 leads")
        leads = await db.leads.find({}, {"_id": 0}).to_list(100)
        for lead in leads:
            for _ in range(random.randint(1, 4)):
                ch = random.choice(["email", "linkedin", "whatsapp", "phone"])
                resp = random.choice([None, "Interested, let's schedule a call", "Thanks for reaching out", None])
                o = {"id": str(uuid.uuid4()), "lead_id": lead["id"], "channel": ch, "message": f"Hi {lead['name'].split()[0]}, I'd love to discuss how Nextcore can help {lead['company']}...", "subject": f"Partnership Opportunity - {lead['company']}" if ch == "email" else "", "status": "replied" if resp else "sent", "sent_at": (datetime.now(timezone.utc) - timedelta(days=random.randint(0, 14))).isoformat(), "sent_by": admin_email, "response": resp, "response_at": (datetime.now(timezone.utc) - timedelta(days=random.randint(0, 7))).isoformat() if resp else None}
                await db.outreach.insert_one(o)
                if ch == "email":
                    st = random.choice(["sent", "delivered", "opened"])
                    opens = random.randint(0, 3) if st == "opened" else 0
                    await db.emails.insert_one({"id": str(uuid.uuid4()), "lead_id": lead["id"], "subject": f"Partnership Opportunity - {lead['company']}", "body": f"<p>Hi {lead['name'].split()[0]}, I'd love to discuss...</p>", "to_email": lead["email"], "status": st, "opens": opens, "clicks": 0, "replies": 0, "score": 35 if opens > 0 else 0, "sent_at": (datetime.now(timezone.utc) - timedelta(days=random.randint(0, 14))).isoformat(), "sent_by": admin_email})
        logger.info("Seeded outreach and email tracking")

    if await db.email_templates.count_documents({}) == 0:
        for t in [
            {"id": str(uuid.uuid4()), "name": "Advanced Template", "subject": "Check this out", "blocks": [{"type": "header", "text": "Welcome", "subtitle": "Hello World"}, {"type": "two_column", "left_content": "Left side", "right_content": "Right side"}, {"type": "social_links", "links": [{"platform": "linkedin", "url": "https://li.com"}, {"platform": "twitter", "url": "https://tw.com"}]}, {"type": "video_embed", "thumbnail_url": "https://img.com/thumb.jpg", "video_url": "https://youtube.com/watch"}, {"type": "footer", "text": "Nextcore Agent"}], "industry": "general", "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat(), "created_by": admin_email},
            {"id": str(uuid.uuid4()), "name": "Welcome Email", "subject": "Welcome to {{company}}", "blocks": [{"type": "header", "text": "Welcome!", "subtitle": "We're glad you're here"}, {"type": "text", "content": "Thank you for joining us..."}, {"type": "button", "text": "Get Started", "url": "#"}, {"type": "footer", "text": "Nextcore Agent"}], "industry": "general", "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat(), "created_by": admin_email}
        ]:
            await db.email_templates.insert_one(t)
        logger.info("Seeded email templates")

    if await db.content.count_documents({}) == 0:
        for c in [
            {"id": str(uuid.uuid4()), "type": "post", "prompt": "Write a one-sentence LinkedIn post for a B2B SaaS launch", "content": "Excited to announce that our team has officially launched [Product Name]\u2014a platform that helps enterprise teams cut manual workflows by up to 60%. #SaaS #B2B #ProductLaunch", "industry": "Software B2B", "created_at": datetime.now(timezone.utc).isoformat(), "created_by": admin_email, "status": "draft", "scheduled_at": None, "platform": None},
            {"id": str(uuid.uuid4()), "type": "script", "prompt": "Create a script for Real Estate", "content": "Opening: 'In today's competitive real estate market...' Body: Highlight 3 key benefits. CTA: Book a demo.", "industry": "Real Estate", "created_at": (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(), "created_by": admin_email, "status": "published", "scheduled_at": None, "platform": None},
            {"id": str(uuid.uuid4()), "type": "post", "prompt": "Create a post for Software B2B", "content": "Unlock the future of B2B engagement with AI-driven outreach. #B2BSales #AIMarketing", "industry": "Software B2B", "created_at": (datetime.now(timezone.utc) - timedelta(days=7)).isoformat(), "created_by": admin_email, "status": "draft", "scheduled_at": None, "platform": None},
            {"id": str(uuid.uuid4()), "type": "video_prompt", "prompt": "Create a video_prompt for Healthcare", "content": "Scene 1: Modern hospital lobby. Scene 2: Doctor on tablet. Scene 3: Scores rising. Narration: 'HealthBridge transforms...'", "industry": "Healthcare", "created_at": (datetime.now(timezone.utc) - timedelta(days=15)).isoformat(), "created_by": admin_email, "status": "draft", "scheduled_at": None, "platform": None}
        ]:
            await db.content.insert_one(c)
        logger.info("Seeded content")

    if await db.pdfs.count_documents({}) == 0:
        for i, p in enumerate([
            {"name": "Test Report", "type": "report", "tags": ["report", "Software B2B"], "company": "TestCo", "industry": "Software B2B"},
            {"name": "Invoice #2024-001", "type": "invoice", "tags": ["finance", "operations"], "company": "", "industry": ""},
            {"name": "Service Agreement - MedCore", "type": "contract", "tags": ["operations", "sales"], "company": "MedCore Health", "industry": "Healthcare"},
            {"name": "ROI Report - E-Learning", "type": "report", "tags": ["finance"], "company": "", "industry": "E-Learning"},
            {"name": "Campaign Brief - AdNova", "type": "proposal", "tags": ["sales", "marketing"], "company": "AdNova Media", "industry": "Ad Tech"},
            {"name": "Market Analysis - Logistics", "type": "report", "tags": ["legal", "operations"], "company": "", "industry": "Logistics"},
        ]):
            pdf_id = str(uuid.uuid4())
            filename = f"{pdf_id}.pdf"
            pdf_bytes = generate_branded_pdf(p["name"], p["type"], p.get("company", ""), p.get("industry", ""), "")
            (PDF_DIR / filename).write_bytes(pdf_bytes)
            size_kb = round(len(pdf_bytes) / 1024, 1)
            await db.pdfs.insert_one({"id": pdf_id, "name": p["name"], "type": p["type"], "status": "ready", "pages": 1, "size_kb": size_kb, "filename": filename, "created_at": (datetime.now(timezone.utc) - timedelta(days=i * 3)).isoformat(), "created_by": admin_email, "tags": p["tags"], "lead_name": "", "company": p.get("company", ""), "industry": p.get("industry", "")})
        logger.info("Seeded PDFs with actual files")

    cred_path = Path("/app/memory/test_credentials.md")
    cred_path.parent.mkdir(parents=True, exist_ok=True)
    cred_path.write_text(f"# Test Credentials\n\n## Admin\n- Email: {admin_email}\n- Password: {admin_password}\n- Role: admin\n\n## Manager\n- Email: manager@nextcore.com\n- Password: manager123\n- Role: manager\n\n## Auth Endpoints\n- POST /api/auth/register\n- POST /api/auth/login\n- GET /api/auth/me\n- POST /api/auth/logout\n\n## Admin Endpoints\n- GET /api/users (list all users)\n- PUT /api/users/:id/role (change role)\n- DELETE /api/users/:id (delete user)\n")
    # Seed manager user
    mgr_email = "manager@nextcore.com"
    existing_mgr = await db.users.find_one({"email": mgr_email})
    if not existing_mgr:
        await db.users.insert_one({"email": mgr_email, "password_hash": hash_password("manager123"), "name": "Manager", "role": "manager", "created_at": datetime.now(timezone.utc)})

@app.on_event("startup")
async def startup():
    await db.users.create_index("email", unique=True)
    await seed_data()
    # Seed default workspace
    if await db.workspaces.count_documents({}) == 0:
        admin = await db.users.find_one({"email": os.environ.get("ADMIN_EMAIL", "admin@nextcore.com")})
        if admin:
            ws_doc = {
                "id": str(uuid.uuid4()), "name": "Default Workspace", "description": "Main workspace for Nextcore Agent",
                "owner_id": str(admin["_id"]), "owner_email": admin["email"],
                "members": [
                    {"user_id": str(admin["_id"]), "email": admin["email"], "name": admin.get("name", "Admin"), "role": "owner", "joined_at": datetime.now(timezone.utc).isoformat()}
                ],
                "stats": {"leads": 0, "campaigns": 0, "outreach": 0},
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            # Add manager to default workspace
            mgr = await db.users.find_one({"email": "manager@nextcore.com"})
            if mgr:
                ws_doc["members"].append({"user_id": str(mgr["_id"]), "email": mgr["email"], "name": mgr.get("name", "Manager"), "role": "manager", "joined_at": datetime.now(timezone.utc).isoformat()})
            await db.workspaces.insert_one(ws_doc)
            await db.users.update_one({"_id": admin["_id"]}, {"$set": {"active_workspace": ws_doc["id"]}})
            if mgr:
                await db.users.update_one({"_id": mgr["_id"]}, {"$set": {"active_workspace": ws_doc["id"]}})
            logger.info("Seeded default workspace")
    # Start campaign scheduler
    asyncio.create_task(campaign_scheduler())
    logger.info("Nextcore Agent API started with all features")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
