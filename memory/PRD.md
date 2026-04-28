# Nextcore Agent - PRD

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Recharts
- **Backend**: FastAPI + Motor (async MongoDB)
- **AI**: Claude Sonnet 4.5 via Emergent LLM Key
- **Email**: SendGrid (SIMULATION mode - add keys for live)
- **PDF**: ReportLab branded generation
- **Real-time**: WebSocket + REST fallback

## All Implemented Features (4 Phases)

### Phase 1 - Core Platform (12 pages)
- JWT Auth (login/register/logout)
- Dashboard (Command Center, stats, top leads, activity)
- Multi-channel Outreach (email/LinkedIn/WhatsApp/phone)
- AI Email Tracking with simulation
- Email Templates
- Lead Management (CRUD, search, filter)
- Pipeline (kanban, drag & drop)
- Analytics (charts, predictions)
- AI Content Studio (Claude Sonnet 4.5)
- PDF Tools

### Phase 2 - Enhanced Features
- CSV Import/Export for leads
- SendGrid email (simulation fallback)
- Branded PDF generation (reports/contracts/proposals/invoices)
- WebSocket real-time notifications

### Phase 3 - Permissions & Editor
- Role-Based Permissions (Admin/Manager/User)
- User Management (admin-only)
- Email Config UI (Settings page)
- Advanced Template Editor (drag-drop, 9 block types, live preview)

### Phase 4 - Campaigns & Testing
- **Drip Campaigns**: Multi-step sequences (Day 1/3/7/14), lead enrollment, auto-execute, personalization ({{name}}/{{company}}/{{industry}})
- **A/B Testing**: Subject + body variants, 50/50 lead split, auto-winner by open_rate or click_rate, comparison dashboard

## Test Credentials
- Admin: admin@nextcore.com / admin123
- Manager: manager@nextcore.com / manager123

## Backlog
- P1: Add SendGrid API key for live email sending
- P2: Scheduled campaign auto-execution (cron-based)
- P2: Team workspace / multi-tenant support
- P3: Advanced reporting / export to PDF
