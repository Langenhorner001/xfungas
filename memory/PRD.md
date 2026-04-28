# Nextcore Agent - PRD

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Recharts (15 pages)
- **Backend**: FastAPI + Motor (async MongoDB) + asyncio scheduler
- **AI**: Claude Sonnet 4.5 via Emergent LLM Key
- **Email**: SendGrid (SIMULATION - add keys for live)
- **PDF**: ReportLab branded generation + dashboard reports
- **Real-time**: WebSocket + REST fallback

## Complete Feature Set (6 Phases, 15 Pages)

### Pages
Dashboard, Outreach, Email Tracking, Templates, Leads, Pipeline, Analytics, Campaigns, A/B Testing, Send Time, Content Studio, PDF Tools, Workspaces, Activity Feed, Settings

### Capabilities
- JWT Auth with 3-tier roles (Admin/Manager/User)
- Multi-channel outreach (email/LinkedIn/WhatsApp/phone)
- AI email tracking with simulation actions
- Template editor (9 block types, drag-drop, live preview)
- Lead management (CRUD, CSV import/export, search, filter)
- Pipeline kanban (drag & drop)
- Analytics (trends, channels, predictions with recharts)
- Drip campaigns (Day 1/3/7/14, auto-scheduler, personalization)
- A/B testing (subject + body, auto-winner by open/click rate)
- Smart send-time optimization (hourly/daily analysis, AI recommendations)
- AI Content Studio (Claude Sonnet 4.5)
- Branded PDF generation (reports, contracts, proposals, invoices)
- Dashboard export to PDF (comprehensive analytics report)
- Team workspaces (multi-tenant, invite, switch, member management)
- Activity feed / audit log (track all team actions)
- WebSocket real-time notifications
- Campaign auto-scheduler (60s background task)

## Test Credentials
- Admin: admin@nextcore.com / admin123
- Manager: manager@nextcore.com / manager123

## Cumulative Test Results
Phase 1: 28/28 | Phase 2: 42/43 | Phase 3: 67/68 | Phase 4: 26/26 | Phase 5: 19/19 | Phase 6: 18/18
