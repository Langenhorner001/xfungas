# Nextcore Agent - PRD

## Original Problem Statement
Replicate the Nextcore Agent multi-channel outreach & analytics platform

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Recharts
- **Backend**: FastAPI + Motor (async MongoDB)
- **Database**: MongoDB
- **AI**: Claude Sonnet 4.5 via Emergent LLM Key
- **Email**: SendGrid (simulation mode - add SENDGRID_API_KEY for live)
- **PDF**: ReportLab branded PDF generation
- **Real-time**: WebSocket + REST fallback

## Implemented Features

### Phase 1 - Core Platform
- Auth (JWT login/register/logout)
- Dashboard (Command Center, stats, top leads, recent activity)
- Multi-channel Outreach (email, LinkedIn, WhatsApp, phone)
- AI Email Tracking with simulation
- Email Templates
- Lead Management (CRUD, search, filter)
- Pipeline (kanban board, drag & drop)
- Analytics (charts, predictions)
- AI Content Studio (Claude Sonnet 4.5)
- PDF Tools

### Phase 2 - Enhanced Features
- CSV Import/Export for leads
- SendGrid email sending (simulation fallback)
- Branded PDF generation (reports, contracts, proposals, invoices)
- WebSocket real-time notifications

### Phase 3 - Permissions & Editor
- **Role-Based Permissions**: Admin (full), Manager (content mgmt), User (view-only)
- **User Management**: Admin can list/promote/demote/delete users
- **Email Config UI**: Settings page showing SendGrid status, test email
- **Advanced Template Editor**: Drag-and-drop blocks, 9 block types, live email preview

## User Roles
- **Admin**: Full access, user management, settings
- **Manager**: Create/edit/delete leads, outreach, templates, content, PDFs
- **User**: View-only, limited create on assigned features

## Test Credentials
- Admin: admin@nextcore.com / admin123
- Manager: manager@nextcore.com / manager123

## Backlog
- P1: Email sequence automation (drip campaigns)
- P2: A/B testing for outreach messages
- P2: Scheduled content publishing
- P3: Advanced PDF customization with templates
- P3: Team workspace / multi-tenant support
