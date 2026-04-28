# Nextcore Agent - PRD

## Original Problem Statement
Replicate the Nextcore Agent multi-channel outreach & analytics platform from the original Emergent preview at https://analytics-command-8.preview.emergentagent.com/

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Recharts (charts)
- **Backend**: FastAPI (Python) with Motor (async MongoDB)
- **Database**: MongoDB
- **AI Integration**: Claude Sonnet 4.5 via Emergent LLM Key for Content Studio

## Core Requirements
1. JWT-based authentication (login, register, logout)
2. Dashboard with Command Center (stats, top leads, recent activity)
3. Multi-channel Outreach (email, LinkedIn, WhatsApp, phone)
4. AI Email Tracking with simulation
5. Email Templates with blocks
6. Lead Management (CRUD, search, filter by industry/status)
7. Pipeline (kanban board with drag & drop)
8. Analytics (engagement trends, channel performance, industry breakdown, AI predictions)
9. AI Content Studio (Claude Sonnet 4.5 powered content generation)
10. PDF Tools (generate reports, contracts, proposals, invoices)

## What's Been Implemented (April 28, 2026)
- Full backend with all 20+ API endpoints
- Full frontend with 9 authenticated pages + login/register
- Seed data: 22 leads, 55+ outreach records, email tracking, 2 templates, 4 content items, 9 PDFs
- Admin seeding with idempotent startup
- Dark theme UI matching original (dark navy background, gold accents)
- All tests passing (28/28 backend, 9/9 frontend pages)

## User Personas
1. **Admin**: Full access to all features, manages leads and campaigns
2. **User**: Standard access, can view and manage their assigned leads

## Prioritized Backlog
- P0: All core features implemented ✅
- P1: Drag & drop pipeline (working with HTML5 drag)
- P2: CSV import/export for leads
- P2: Real email sending integration
- P3: User role-based permissions
- P3: Advanced template editor with preview

## Next Tasks
1. CSV import/export functionality for Leads
2. Real email integration (SendGrid/Resend)
3. PDF file generation with actual branded templates
4. User roles & permissions system
5. Real-time notifications with WebSocket
