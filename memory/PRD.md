# Nextcore Agent - PRD

## Original Problem Statement
Replicate the Nextcore Agent multi-channel outreach & analytics platform from the original Emergent preview at https://analytics-command-8.preview.emergentagent.com/

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Recharts (charts)
- **Backend**: FastAPI (Python) with Motor (async MongoDB)
- **Database**: MongoDB
- **AI Integration**: Claude Sonnet 4.5 via Emergent LLM Key for Content Studio
- **Email**: SendGrid (simulation mode - add SENDGRID_API_KEY for live sending)
- **PDF**: ReportLab for branded PDF generation
- **Real-time**: WebSocket + REST fallback for notifications

## Core Requirements
1. JWT-based authentication (login, register, logout)
2. Dashboard with Command Center (stats, top leads, recent activity)
3. Multi-channel Outreach (email, LinkedIn, WhatsApp, phone)
4. AI Email Tracking with simulation
5. Email Templates with blocks
6. Lead Management (CRUD, search, filter, CSV import/export)
7. Pipeline (kanban board with drag & drop)
8. Analytics (engagement trends, channel performance, industry breakdown, AI predictions)
9. AI Content Studio (Claude Sonnet 4.5 powered)
10. PDF Tools (generate branded reports/contracts/proposals/invoices with download)
11. Real-time notifications (WebSocket + REST)
12. Email sending (SendGrid with simulation fallback)

## What's Been Implemented

### Phase 1 (April 28, 2026)
- Full backend with 20+ API endpoints
- Full frontend with 9 authenticated pages + login/register
- Seed data: 22 leads, 55+ outreach records, email tracking, templates, content, PDFs
- Dark theme UI matching original (dark navy background, gold accents)
- All tests passing (28/28 backend, 9/9 frontend pages)

### Phase 2 (April 28, 2026)
- **CSV Import/Export**: Export all leads to CSV, import from CSV with validation
- **SendGrid Email**: Full infrastructure ready, simulation mode when no API key
- **Branded PDF Generation**: ReportLab generates actual PDFs (reports, contracts, proposals, invoices)
- **WebSocket Notifications**: Real-time notifications for lead added, outreach sent, email events
- Tests: 42/43 backend passed, all frontend features verified

## Prioritized Backlog
- P0: All core features implemented
- P1: User role-based permissions
- P2: Advanced template editor with live preview
- P2: Email A/B testing
- P3: Scheduled content publishing
- P3: Advanced PDF customization
