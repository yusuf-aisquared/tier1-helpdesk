# IPPSA Helpdesk System

A Tier 1 support ticket management system for IPPSA (Integrated Personnel and Pay System - Army).

## Features

- **Role-based Access Control**
  - **Workers**: View basic ticket info (sender name, email)
  - **Supervisors**: View additional details (AI analysis, military rank indicators)

- **AI-Powered Suggestions**
  - Searches vector database of 500+ past tickets for similar issues
  - Uses Claude to generate response suggestions
  - Three suggestion types:
    - **Suggested Response**: AI-generated fix based on similar past tickets
    - **Escalation**: Recommends forwarding to supervisor
    - **Duplicate Query**: Identifies similar past queries

- **Ticket Management**
  - View ticket list with status filtering
  - Compose and edit responses
  - Send, escalate, or dismiss tickets
  - Track ticket history and status

## Tech Stack

- **Backend**: FastAPI + PostgreSQL + pgvector
- **Frontend**: React + TypeScript + Vite
- **AI**: Claude API (Anthropic)
- **Vector DB**: PostgreSQL with pgvector extension

## Setup

### 1. Configure Environment

Copy `.env_template` to `.env` and fill in credentials:

```bash
cp .env_template .env
```

Required variables:
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` - PostgreSQL connection
- `ANTHROPIC_API_KEY` - For AI suggestions (optional, uses defaults if not set)
- `JWT_SECRET_KEY` - Secret for JWT token signing (change in production)

### 2. Backend Setup

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run database setup (creates users and additional tables)
python scripts/setup_database.py

# Start the API server
uvicorn backend.main:app --reload --port 8000
```

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will be available at http://localhost:5173

### 4. Demo Login

Use these demo accounts (created by setup script):

| Username | Password | Role |
|----------|----------|------|
| worker1 | password123 | Worker |
| worker2 | password123 | Worker |
| supervisor1 | password123 | Supervisor |

## API Endpoints

### Authentication
- `POST /auth/login` - Login and get JWT token
- `GET /me` - Get current user info

### Tickets
- `GET /tickets/` - List tickets (role-filtered data)
- `GET /tickets/{id}` - Get ticket details
- `GET /tickets/{id}/suggestion` - Get AI suggestion for ticket
- `POST /tickets/{id}/respond` - Submit response (send/escalate/dismiss)
- `PATCH /tickets/{id}/status` - Update ticket status
- `GET /tickets/stats/summary` - Get ticket statistics

## Database Schema

### Existing Tables (helpdesk schema)
- `incoming_emails` - Support tickets from email
- `kb_tickets` - Knowledge base with embeddings for similarity search

### New Tables (created by setup script)
- `users` - Worker/supervisor accounts
- `ticket_responses` - Response history
- `ticket_assignments` - Escalation assignments

## Project Structure

```
Helpdesk-IPPSA/
├── backend/
│   ├── main.py           # FastAPI app
│   ├── config.py         # Environment config
│   ├── database.py       # DB connection pool
│   ├── auth.py           # JWT authentication
│   ├── models.py         # Pydantic models
│   ├── ai_service.py     # Claude + vector search
│   └── routes/
│       ├── auth.py       # Auth endpoints
│       └── tickets.py    # Ticket endpoints
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── api.ts        # API client
│   │   ├── types.ts      # TypeScript types
│   │   ├── context/      # Auth context
│   │   ├── components/   # Layout, etc.
│   │   └── pages/        # Login, TicketList, TicketDetail
│   └── package.json
├── scripts/
│   ├── explore_database.py   # DB exploration
│   └── setup_database.py     # Schema setup
├── requirements.txt
└── .env_template
```

## Future Enhancements

- [ ] Neo4j knowledge graph for action suggestions
- [ ] Email sending integration
- [ ] Ticket assignment workflow
- [ ] Performance dashboards
- [ ] Audit logging
