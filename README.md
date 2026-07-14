# Supply Chain Disruption Monitor Agent

> **AI-powered supply chain risk assessment agent** with real-time monitoring, multi-provider LLM reasoning, human-in-the-loop approval workflow, and immutable audit trail.

![Tech Stack](https://img.shields.io/badge/Backend-Python%2FFastAPI-009688?logo=python)
![Frontend](https://img.shields.io/badge/Frontend-React%2FTypeScript-61DAFB?logo=react)
![Database](https://img.shields.io/badge/Database-Supabase%2FPostgreSQL-3ECF8E?logo=supabase)
![LLM](https://img.shields.io/badge/LLM-Multi--Provider-8A2BE2?logo=openai)
![Deploy](https://img.shields.io/badge/Deploy-Vercel-000000?logo=vercel)

---

## Overview

Supply chain disruptions cost enterprises billions annually. This agent automates the detection and response workflow:

- **Before:** Manual monitoring → slow response → cascading delays
- **After:** Automated risk assessment → real-time recommendations → human-approved actions → documented audit trail

### Key Features

- 🔍 **Real-time Risk Assessment** — Aggregates news, weather, customs, and logistics data
- 🧠 **Multi-Provider LLM** — Claude, DeepSeek, GPT-4o, Groq (swap without code changes)
- ✅ **Human-in-the-Loop** — Managers review and approve/reject AI recommendations
- 📋 **Immutable Audit Trail** — Every decision documented for compliance
- 📊 **Interactive Dashboard** — Shipment tracking, risk cards, approval interface
- 🚀 **Deployable on Vercel** — Full-stack deployment with Python backend + React frontend

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   Frontend (React + TypeScript)              │
│  Dashboard │ Shipment Cards │ Risk Cards │ Approval UI     │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST API
┌──────────────────────────▼──────────────────────────────────┐
│              API Layer (Python / FastAPI)                    │
│  /api/shipments  │ /api/risks/assess  │ /api/recommendations│
│  /api/audit/log  │ /api/users          │ /api/health        │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│         Agent Service (Multi-Provider LLM Abstraction)      │
│  Claude │ DeepSeek │ GPT-4o │ Groq                         │
│  Unified request/response │ Retry logic │ Cost tracking    │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│              External Tools (Mock Data for MVP)              │
│  News API │ Weather API │ Customs │ Suppliers │ Routes     │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│            Persistence Layer (Supabase / PostgreSQL)         │
│  shipments │ risk_assessments │ recommendations │ audit_logs│
└─────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
supply_chain_monitor_agent/
├── api/                            # Python FastAPI backend
│   ├── index.py                    # App entry point + Mangum handler
│   ├── config.py                   # Environment settings
│   ├── database.py                 # asyncpg connection pool
│   ├── models.py                   # Schema reference
│   ├── schemas.py                  # Pydantic request/response schemas
│   ├── routers/
│   │   ├── shipments.py            # Shipment CRUD
│   │   ├── risks.py                # Risk assessment trigger + list
│   │   ├── recommendations.py      # Approval workflow
│   │   ├── audit.py                # Audit trail
│   │   └── users.py                # User management
│   ├── services/
│   │   ├── llm_service.py          # Multi-provider LLM abstraction
│   │   ├── agent_loop.py           # Main agent risk assessment loop
│   │   ├── tools.py                # Tool definitions + mock data
│   │   └── notification_service.py # Email/alert notifications
│   └── utils/
│       └── audit.py                # Audit logging utility
├── frontend/                       # React frontend
│   ├── src/
│   │   ├── App.tsx                 # App layout + routing
│   │   ├── main.tsx                # Entry point
│   │   ├── index.css               # Tailwind styles
│   │   ├── components/
│   │   │   ├── ShipmentCard.tsx     # Shipment display card
│   │   │   ├── RiskAssessmentCard.tsx # Risk score visualization
│   │   │   ├── RecommendationCard.tsx  # Approval interface
│   │   │   ├── AuditTrailViewer.tsx    # Audit log timeline
│   │   │   └── RiskBadge.tsx       # Risk level badge
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx       # Main shipment dashboard
│   │   │   ├── ShipmentDetail.tsx  # Shipment detail + tabs
│   │   │   └── NewShipment.tsx     # Create shipment form
│   │   ├── services/
│   │   │   └── api.ts              # API client (axios)
│   │   └── hooks/
│   │       └── useApi.ts           # React Query hooks
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── vercel.json
├── data/
│   ├── schema.sql                  # Database migration
│   └── test_scenarios.json         # Evaluation test cases
├── .env                            # Environment variables (git-ignored)
├── .env.example                    # Environment template
├── requirements.txt                # Python dependencies
├── vercel.json                     # Root Vercel config
├── specifications.md               # Full project specification
└── README.md                       # This file
```

---

## Quick Start

### Prerequisites

- **Python 3.12** — [Download](https://python.org/downloads/)  
  ⚠️ Python 3.13+ is not yet supported (pydantic-core has no pre-built wheel)
- **Node.js 18+** — [Download](https://nodejs.org)
- **Supabase Account** — [Sign up (free)](https://supabase.com)
- **DeepSeek API Key** — [Get API key](https://platform.deepseek.com)

### 1. Clone & Setup Environment

```bash
git clone https://github.com/osamahabib5/supply-chain-disruption-monitor
cd supply-chain-disruption-monitor

# Copy environment template
cp .env.example .env

# Edit .env with your keys:
#   DEEPSEEK_API_KEY=sk-your-key
#   DATABASE_URL=postgresql://postgres.[REF]:[PASSWORD]@aws-0-us-east-1.pooler.supabase.com:6543/postgres
```

### 2. Setup Database (Supabase)

1. Create a new Supabase project at [supabase.com](https://supabase.com)
2. Go to **Settings → Database → Connection string** → copy the **Session pooler** connection string
3. Paste it as `DATABASE_URL` in your `.env` file
4. Go to **SQL Editor** → paste the contents of `data/schema.sql` → **Run**

### 3. Install Dependencies

```bash
# Create Python 3.12 virtual environment (REQUIRED — 3.13+ not supported)
py -3.12 -m venv venv        # Windows
python3.12 -m venv venv       # macOS/Linux

# Activate the virtual environment
venv/Scripts/activate         # Windows
source venv/bin/activate      # macOS/Linux

# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd frontend && npm install && cd ..
```

### 4. Run Locally

```bash
# Terminal 1: Start backend API (port 8000)
venv/Scripts/python.exe -m uvicorn api.index:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Start frontend dev server (port 5173)
cd frontend && npm run dev
```

Open [http://localhost:5173](http://localhost:5173) to view the dashboard.

### 5. API Documentation

Once the backend is running, access interactive API docs:
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## API Endpoints

| Method | Endpoint                         | Description                          |
|--------|----------------------------------|--------------------------------------|
| `GET`  | `/api/health`                    | Health check                         |
| `GET`  | `/api/shipments/`                | List all shipments                   |
| `POST` | `/api/shipments/`                | Create a new shipment                |
| `GET`  | `/api/shipments/{shipment_id}`   | Get shipment by ID                   |
| `PUT`  | `/api/shipments/{shipment_id}`   | Update shipment                      |
| `DELETE`| `/api/shipments/{shipment_id}`  | Delete shipment                      |
| `POST` | `/api/risks/assess`              | Trigger risk assessment for shipment |
| `GET`  | `/api/risks/list`                | List risk assessments                |
| `GET`  | `/api/risks/{assessment_id}`     | Get specific risk assessment         |
| `GET`  | `/api/recommendations/list`      | List recommendations                 |
| `GET`  | `/api/recommendations/{id}`      | Get specific recommendation          |
| `POST` | `/api/recommendations/review`    | Approve or reject recommendation     |
| `GET`  | `/api/audit/log`                 | Retrieve audit trail                 |
| `GET`  | `/api/users/`                    | List users                           |
| `POST` | `/api/users/`                    | Create user                          |

### Example: Trigger Risk Assessment

```bash
curl -X POST http://localhost:8000/api/risks/assess \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "SH-2024-07-001", "llm_provider": "deepseek"}'
```

### Example: Approve a Recommendation

```bash
curl -X POST http://localhost:8000/api/recommendations/review \
  -H "Content-Type: application/json" \
  -d '{"recommendation_id": "<uuid>", "action": "approve", "notes": "Agreed, rerouting via Busan"}'
```

---

## Multi-Provider LLM Abstraction

The agent supports multiple LLM providers with a unified interface. Switch providers by changing a single parameter:

```python
# In request:
POST /api/risks/assess
{ "shipment_id": "SH-001", "llm_provider": "gpt4o" }

# Or set default in .env:
DEFAULT_LLM_PROVIDER=deepseek
```

| Provider   | Model               | Cost (1K tokens) | Best For                |
|------------|---------------------|-------------------|-------------------------|
| DeepSeek   | deepseek-chat       | $0.00014/$0.00028 | Best cost-performance   |
| GPT-4o     | gpt-4o              | $0.005/$0.015     | Most capable            |
| Claude     | claude-sonnet-4     | $0.003/$0.015     | Best reasoning          |
| Groq       | llama-3.1-70b       | $0.0001/$0.0001   | Fastest + cheapest      |

---

## Deployment to Vercel

### Prerequisites

1. [Vercel account](https://vercel.com) (free tier works)
2. [Vercel CLI](https://vercel.com/cli): `npm i -g vercel`
3. All environment variables set in Vercel dashboard

### Deploy Steps

```bash
# Install Vercel CLI
npm i -g vercel

# Login
vercel login

# Deploy from project root
vercel

# Follow prompts:
#   - Set up and deploy: Yes
#   - Which scope: (your account)
#   - Link to existing project: No
#   - Project name: supply-chain-monitor
#   - Root directory: ./
#   - Override settings: No
```

### Environment Variables in Vercel

Set these in your Vercel project dashboard (**Settings → Environment Variables**):

```
DEEPSEEK_API_KEY=sk-your-key
DATABASE_URL=postgresql://postgres.[REF]:[PASSWORD]@aws-0-us-east-1.pooler.supabase.com:6543/postgres
CORS_ORIGINS=https://your-app.vercel.app
APP_ENV=production
```

### Production URL

Your app will be live at: `https://supply-chain-monitor.vercel.app`

- **Frontend:** `https://supply-chain-monitor.vercel.app/`
- **API:** `https://supply-chain-monitor.vercel.app/api/health`

---

## Evaluation & Testing

The project includes 10 labeled test scenarios covering weather, geopolitical, congestion, supplier, and low-risk cases.

```bash
# Run evaluation harness
python -m pytest api/tests/ -v

# Or manually test an assessment:
curl -X POST http://localhost:8000/api/risks/assess \
  -H "Content-Type: application/json" \
  -d '{"shipment_id": "SH-2024-07-001", "llm_provider": "deepseek"}'
```

### Metrics Tracked
- **Risk Classification Accuracy:** % correct risk level predictions
- **Recommendation Quality:** % aligned with expected actions
- **Reasoning Score:** Human evaluation of LLM explanations
- **Cost Prediction Error:** How close to realistic numbers
- **Response Time:** < 30 seconds per assessment target

---

## Technology Stack

| Layer          | Technology                        |
|----------------|-----------------------------------|
| **Backend**    | Python 3.12, FastAPI, Mangum      |
| **Frontend**   | React 18, TypeScript, TailwindCSS |
| **Data Fetch** | TanStack React Query, Axios       |
| **Database**   | Supabase (PostgreSQL), asyncpg   |
| **LLM**        | DeepSeek, Claude, GPT        |
| **Deployment** | Vercel (frontend + serverless API)|
| **Charts**     | Recharts                          |
| **Icons**      | Lucide React                      |

---

## Success Criteria

- ✅ Multi-provider LLM abstraction works seamlessly
- ✅ Agent correctly identifies risk levels on 80%+ of test scenarios
- ✅ Recommendations align with expected actions on 75%+ of test cases
- ✅ Response time < 30 seconds per assessment
- ✅ Zero data loss (audit trail is immutable)
- ✅ Live demo accessible at public URL
- ✅ Database persists data across sessions
- ✅ Human approval workflow is intuitive

---

## Portfolio Pitch Angles

### For Flexport
*"Built a real-time supply chain disruption monitor that automatically assesses risks and recommends mitigation strategies. Multi-provider LLM abstraction lets you switch between Claude, DeepSeek, and GPT-4o."*

### For project44
*"Built an AI agent that transforms supply chain visibility data into actionable recommendations. The agent reasons about impact to specific shipments and recommends alternatives."*

### For Celonis
*"Built an agent that identifies process deviations in supply chain workflows. The LLM reasons over process mining data to flag risks and recommend corrective actions."*

---

## License

MIT — Feel free to use, modify, and distribute.

---

## Author

Built by [Osama Habib](https://github.com/osamahabib5)

---

**⭐ If you find this useful, star the repo!**
