# Supply Chain Disruption Monitor Agent — Project Specification

## 1. Project Overview

### Mission Statement
Build an AI-powered agent that monitors supply chain risks in real-time by aggregating news, weather, and operational data, then recommends proactive mitigation strategies with human review and audit trail.

### Value Proposition
Supply chain disruptions cost enterprises billions annually. This agent automates the detection and response workflow:
- **Before:** Manual monitoring (email alerts, scattered data sources) → slow response → cascading delays
- **After:** Automated risk assessment (APIs + LLM reasoning) → real-time recommendations → human-approved actions → documented audit trail

### Business Impact
- Prevent 48+ hour shipment delays by flagging risks 24-48 hours early
- Reduce manual monitoring overhead (ops team spends 2-3 hours/day tracking risks)
- Quantifiable: Each prevented delay = $10K-$50K+ in supply chain cost savings

### Portfolio Context
This is a production-grade agent demonstration that shows:
- Multi-provider LLM abstraction (same as prior auth project, but in supply chain context)
- Real-time data integration (APIs + external data sources)
- Agentic reasoning loop (assess risk → recommend action → human review)
- Human-in-the-loop safety mechanisms
- Audit trail and compliance documentation
- Deployment-ready code with evaluation discipline

---

## 2. Core Architecture

### 2.1 High-Level Workflow

```
Supply Chain Event (New Shipment Created)
    ↓
Data Aggregation (News, Weather, Customs, Logistics)
    ↓
LLM Agent Analysis (Risk Assessment + Recommendation Generation)
    ↓
Human Review (Manager Approves/Rejects)
    ↓
Action Execution (Alert, Reroute Recommendation, etc.)
    ↓
Audit Trail Logging (All decisions documented)
    ↓
Dashboard Visualization (Risk timeline, approval history)
```

### 2.2 System Components

```
┌─────────────────────────────────────────────────────────────────┐
│                      Frontend (React)                            │
│  - Shipment tracking dashboard                                  │
│  - Risk assessment cards (color-coded severity)                 │
│  - Recommendation review interface (approve/reject)             │
│  - Audit trail viewer (timestamped decisions)                   │
└─────────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────────┐
│                API Layer (Python / FastAPI)                     │
│  - /api/shipments/ (GET/POST) → manage shipments               │
│  - /api/risks/assess (POST) → trigger risk assessment          │
│  - /api/recommendations/review (POST) → human approval          │
│  - /api/audit/log (GET) → retrieve decision history            │
│  - /api/health (GET) → health check                             │
└─────────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────────┐
│               Agent Service (Multi-Provider LLM)                │
│  Provider Abstraction Layer:                                    │
│  - Claude (default) / DeepSeek / GPT-4o / Groq                 │
│  - Normalized request/response format                           │
│  - Provider-specific error handling                             │
└─────────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────────┐
│            External Data Sources (Tool Use)                     │
│  - News API (port disruptions, geopolitical events)            │
│  - Weather API (hurricanes, typhoons, snow)                    │
│  - Customs/Port APIs (delays, congestion)                      │
│  - Supplier Database (contact, status, alternatives)           │
│  - Shipment DB (origin, destination, goods, timeline)          │
└─────────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────────┐
│              Persistence Layer (Supabase/PostgreSQL)            │
│  - Shipments table                                              │
│  - Risk assessments table                                       │
│  - Recommendations table                                        │
│  - Audit logs table (immutable)                                 │
│  - Users/approvers table                                        │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Data Model & Schema

### 3.1 Core Tables

#### `shipments`
```sql
CREATE TABLE shipments (
  id UUID PRIMARY KEY,
  shipment_id VARCHAR UNIQUE NOT NULL,
  origin_port VARCHAR NOT NULL,           -- e.g., "Port of Shanghai"
  destination_port VARCHAR NOT NULL,
  origin_country VARCHAR,
  destination_country VARCHAR,
  goods_type VARCHAR,                     -- e.g., "Electronics", "Perishables"
  cargo_weight_kg NUMERIC,
  shipping_line VARCHAR,
  estimated_departure DATE,
  estimated_arrival DATE,
  status VARCHAR DEFAULT 'in_transit',    -- in_transit, delayed, diverted, delivered
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);
```

#### `risk_assessments`
```sql
CREATE TABLE risk_assessments (
  id UUID PRIMARY KEY,
  shipment_id UUID REFERENCES shipments(id),
  assessment_timestamp TIMESTAMP DEFAULT NOW(),
  risk_level VARCHAR CHECK (risk_level IN ('low', 'medium', 'high', 'critical')),
  risk_score NUMERIC(3,1),                -- 0.0 to 10.0
  risk_factors JSONB,                     -- {weather: 7.5, geopolitical: 3.2, customs: 2.0}
  llm_provider VARCHAR,                   -- claude, deepseek, gpt4o, groq
  llm_response JSONB,                     -- full LLM output for transparency
  created_at TIMESTAMP DEFAULT NOW()
);
```

#### `recommendations`
```sql
CREATE TABLE recommendations (
  id UUID PRIMARY KEY,
  risk_assessment_id UUID REFERENCES risk_assessments(id),
  shipment_id UUID REFERENCES shipments(id),
  recommendation_type VARCHAR,            -- reroute, delay, expedite, escalate
  recommendation_text TEXT,               -- human-readable description
  alternative_routes JSONB,               -- [{port: "Port of Rotterdam", eta: "2024-08-15"}]
  estimated_cost_impact NUMERIC,          -- positive = savings, negative = cost
  approved_by_user_id UUID,
  approval_status VARCHAR DEFAULT 'pending', -- pending, approved, rejected
  approval_timestamp TIMESTAMP,
  approval_notes TEXT,
  executed BOOLEAN DEFAULT FALSE,
  execution_timestamp TIMESTAMP,
  created_at TIMESTAMP DEFAULT NOW()
);
```

#### `audit_logs`
```sql
CREATE TABLE audit_logs (
  id UUID PRIMARY KEY,
  action_type VARCHAR,                    -- risk_assessed, recommendation_created, recommendation_approved, action_executed
  shipment_id UUID REFERENCES shipments(id),
  user_id UUID,
  user_email VARCHAR,
  action_details JSONB,                   -- full context of action
  timestamp TIMESTAMP DEFAULT NOW(),
  ip_address VARCHAR,
  status VARCHAR DEFAULT 'completed'      -- for future tracking of async actions
);
```

#### `users`
```sql
CREATE TABLE users (
  id UUID PRIMARY KEY,
  email VARCHAR UNIQUE NOT NULL,
  name VARCHAR NOT NULL,
  role VARCHAR,                           -- admin, manager, viewer
  department VARCHAR,                     -- operations, procurement, logistics
  can_approve_recommendations BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP DEFAULT NOW()
);
```

### 3.2 Indexes
```sql
CREATE INDEX idx_shipments_status ON shipments(status);
CREATE INDEX idx_risk_assessments_shipment ON risk_assessments(shipment_id);
CREATE INDEX idx_risk_assessments_created ON risk_assessments(created_at DESC);
CREATE INDEX idx_recommendations_status ON recommendations(approval_status);
CREATE INDEX idx_audit_logs_shipment ON audit_logs(shipment_id);
CREATE INDEX idx_audit_logs_timestamp ON audit_logs(timestamp DESC);
```

---

## 4. Agent Design & Tool Use

### 4.1 LLM Agent Loop

**System Prompt:**
```
You are a supply chain risk assessment agent. Your job is to analyze supply chain conditions for active shipments and recommend mitigation strategies.

You have access to tools that provide real-time data on weather, news, customs, and shipment logistics. Use these tools to build a comprehensive risk picture, then generate recommendations that minimize supply chain disruption.

Your assessment should consider:
1. Weather events (hurricanes, typhoons, heavy snow) that could delay ports
2. Geopolitical events (tariffs, port strikes, sanctions) that impact routing
3. Customs/port congestion that delays clearance
4. Supplier/carrier status (bankruptcies, service changes)
5. Alternative routing options and their cost/time tradeoffs

Always show your reasoning: explain which factors contributed to your risk score and why you're recommending a specific action.

Be concise, specific, and data-driven. Format your final recommendation as structured JSON.
```

### 4.2 Tool Definitions

#### Tool 1: `fetch_news_alerts`
```json
{
  "name": "fetch_news_alerts",
  "description": "Search recent news for supply chain disruptions (port strikes, natural disasters, geopolitical events, sanctions)",
  "input_schema": {
    "type": "object",
    "properties": {
      "origin_port": {
        "type": "string",
        "description": "Port of origin (e.g., 'Shanghai', 'Rotterdam')"
      },
      "destination_country": {
        "type": "string",
        "description": "Country of destination"
      },
      "goods_type": {
        "type": "string",
        "description": "Type of cargo (e.g., 'electronics', 'chemicals')"
      },
      "days_back": {
        "type": "integer",
        "description": "Search news from last N days (default 7)"
      }
    },
    "required": ["origin_port", "destination_country"]
  }
}
```

#### Tool 2: `fetch_weather_data`
```json
{
  "name": "fetch_weather_data",
  "description": "Get weather forecasts for ports along shipping route (hurricanes, storms, flooding risk)",
  "input_schema": {
    "type": "object",
    "properties": {
      "port_name": {
        "type": "string",
        "description": "Port name and country (e.g., 'Port of Shanghai, China')"
      },
      "forecast_days": {
        "type": "integer",
        "description": "Forecast horizon (1-14 days)"
      },
      "alert_thresholds": {
        "type": "object",
        "description": "Wind speed (mph), precipitation (mm), etc.",
        "properties": {
          "wind_speed_mph": {"type": "integer"},
          "precipitation_mm": {"type": "integer"}
        }
      }
    },
    "required": ["port_name"]
  }
}
```

#### Tool 3: `check_customs_delays`
```json
{
  "name": "check_customs_delays",
  "description": "Check customs clearance delays and congestion at destination port",
  "input_schema": {
    "type": "object",
    "properties": {
      "destination_port": {
        "type": "string",
        "description": "Port of destination"
      },
      "goods_type": {
        "type": "string",
        "description": "Type of cargo (triggers different clearance times)"
      },
      "destination_country": {
        "type": "string",
        "description": "Country (varies by trade agreements)"
      }
    },
    "required": ["destination_port"]
  }
}
```

#### Tool 4: `fetch_supplier_status`
```json
{
  "name": "fetch_supplier_status",
  "description": "Check alternative suppliers, carriers, or ports if current routing is blocked",
  "input_schema": {
    "type": "object",
    "properties": {
      "origin_region": {
        "type": "string",
        "description": "Region where cargo originates (e.g., 'Southeast Asia')"
      },
      "destination_region": {
        "type": "string",
        "description": "Target destination region"
      },
      "goods_type": {
        "type": "string",
        "description": "Cargo type (determines which suppliers are relevant)"
      },
      "time_constraint_days": {
        "type": "integer",
        "description": "How quickly do we need an alternative?"
      }
    },
    "required": ["origin_region", "destination_region"]
  }
}
```

#### Tool 5: `calculate_route_alternatives`
```json
{
  "name": "calculate_route_alternatives",
  "description": "Calculate alternative shipping routes with cost/time tradeoffs",
  "input_schema": {
    "type": "object",
    "properties": {
      "origin_port": {"type": "string"},
      "destination_port": {"type": "string"},
      "cargo_weight_kg": {"type": "number"},
      "goods_type": {"type": "string"},
      "required_arrival_date": {"type": "string", "format": "date"},
      "exclude_countries": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Countries to avoid (sanctions, strikes, etc.)"
      }
    },
    "required": ["origin_port", "destination_port"]
  }
}
```

### 4.3 Agent Loop Pseudocode

```python
def assess_shipment_risk(shipment_id):
    """
    Main agent loop: assess risk for a shipment and generate recommendation
    """
    shipment = fetch_shipment(shipment_id)
    
    # Step 1: Gather data
    news_alerts = tool_fetch_news_alerts(
        origin_port=shipment.origin_port,
        destination_country=shipment.destination_country,
        goods_type=shipment.goods_type
    )
    
    weather = tool_fetch_weather_data(
        port_name=shipment.origin_port,
        forecast_days=5
    )
    
    customs_delays = tool_check_customs_delays(
        destination_port=shipment.destination_port,
        goods_type=shipment.goods_type
    )
    
    # Step 2: Build LLM context
    context = {
        "shipment": shipment,
        "news_alerts": news_alerts,
        "weather_forecast": weather,
        "customs_status": customs_delays,
        "current_timestamp": now()
    }
    
    # Step 3: Call LLM with tools
    llm_response = call_llm_with_tools(
        system_prompt=AGENT_SYSTEM_PROMPT,
        user_message=f"Assess risk for shipment {shipment_id}. Context: {json(context)}",
        available_tools=[
            fetch_news_alerts,
            fetch_weather_data,
            check_customs_delays,
            fetch_supplier_status,
            calculate_route_alternatives
        ],
        model=get_model_from_config()  # multi-provider abstraction
    )
    
    # Step 4: Parse LLM response
    risk_assessment = parse_risk_score(llm_response)
    recommendation = parse_recommendation(llm_response)
    
    # Step 5: Store in database
    store_risk_assessment(shipment_id, risk_assessment)
    store_recommendation(shipment_id, recommendation)
    
    # Step 6: Return for human review
    return {
        "shipment_id": shipment_id,
        "risk_level": risk_assessment.risk_level,
        "risk_score": risk_assessment.risk_score,
        "recommendation": recommendation,
        "reasoning": llm_response.reasoning,
        "awaiting_approval": True
    }
```

---

## 5. Multi-Provider LLM Abstraction

### 5.1 Provider Configuration
```python
# api/services/llm_service.py

PROVIDER_CONFIGS = {
    "claude": {
        "name": "claude",
        "model": "claude-sonnet-4-20250514",
        "api_key_env": "ANTHROPIC_API_KEY",
        "base_url": "https://api.anthropic.com/v1/messages",
        "cost_per_1k_input": 0.003,
        "cost_per_1k_output": 0.015,
    },
    "deepseek": {
        "name": "deepseek",
        "model": "deepseek-chat",
        "api_key_env": "DEEPSEEK_API_KEY",
        "base_url": "https://api.deepseek.com/v1/chat/completions",
        "cost_per_1k_input": 0.00014,
        "cost_per_1k_output": 0.00028,
    },
    "gpt4o": {
        "name": "gpt4o",
        "model": "gpt-4o",
        "api_key_env": "OPENAI_API_KEY",
        "base_url": "https://api.openai.com/v1/chat/completions",
        "cost_per_1k_input": 0.005,
        "cost_per_1k_output": 0.015,
    },
    "groq": {
        "name": "groq",
        "model": "llama-3.1-70b-versatile",
        "api_key_env": "GROQ_API_KEY",
        "base_url": "https://api.groq.com/openai/v1/chat/completions",
        "cost_per_1k_input": 0.0001,
        "cost_per_1k_output": 0.0001,
    },
}
```

### 5.2 Abstraction Layer (Python)
```python
# api/services/llm_service.py

@dataclass
class LLMRequest:
    """Normalized LLM request."""
    system_prompt: str
    user_message: str
    tools: list[ToolDefinition] = field(default_factory=list)
    provider: str = "deepseek"
    temperature: float = 0.3
    max_tokens: int = 2000

@dataclass
class LLMResponse:
    """Normalized LLM response."""
    provider: str
    content: str
    tool_calls: list[dict] = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    cost_usd: float = 0.0

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
async def call_llm(request: LLMRequest) -> LLMResponse:
    """Call the LLM with automatic provider detection and response normalization."""
    if request.provider in ("deepseek", "gpt4o", "groq"):
        return await _call_openai_compatible(provider, config, api_key, request)
    elif request.provider == "claude":
        return await _call_claude(config, api_key, request)
```

**Key design decisions:**
- Uses `httpx` for async HTTP across all providers
- `tenacity` for retry logic with exponential backoff
- `dataclasses` for type-safe request/response
- Unified cost calculation per provider

---

## 6. Human-in-the-Loop Review Workflow

### 6.1 Approval Interface Requirements

**Recommendation Card Display:**
```
┌─────────────────────────────────────────────────────┐
│  SHIPMENT: SH-2024-07-001                           │
│  Shanghai → Rotterdam | Electronics | 45 tons       │
├─────────────────────────────────────────────────────┤
│  RISK LEVEL: HIGH (7.2/10)                          │
│  Risk Factors:                                      │
│  • Typhoon forecast: +3.5                           │
│  • Port congestion: +2.1                            │
│  • Customs delays (electronics): +1.6               │
├─────────────────────────────────────────────────────┤
│  RECOMMENDATION: Reroute via Busan                  │
│  Estimated Impact: +2 days, -$5,000                 │
│  Alternative: Port of Hamburg (+3 days, -$2,500)   │
├─────────────────────────────────────────────────────┤
│  REASONING:                                         │
│  Typhoon approaching Shanghai in 48 hours with     │
│  65+ mph winds. Current route delays estimated at  │
│  5-7 days. Busan route adds 2 days but avoids      │
│  typhoon impact and reduces total delay to 2 days. │
├─────────────────────────────────────────────────────┤
│  [APPROVE] [REJECT] [REQUEST MORE INFO]             │
└─────────────────────────────────────────────────────┘
```

### 6.2 Approval Flow
```
Recommendation Generated
    ↓
Email sent to approvers (subject: "Action Required: SH-2024-07-001")
    ↓
Manager opens recommendation in dashboard
    ↓
Reviews risk factors + reasoning + alternatives
    ↓
[APPROVE] → Action marked approved in DB
            → Audit log: "recommendation_approved by user@company.com"
            → Email: "Recommendation approved. Notifying logistics team..."
            
OR [REJECT] → Action marked rejected
           → Approver can add notes: "We have standing agreement with Shanghai carrier"
           → Audit log: "recommendation_rejected"
```

### 6.3 Approval SLA & Escalation
```
Recommendation Status Timeline:
- T+0 min:   Recommendation created, email sent
- T+15 min:  Slack notification to approvers (if configured)
- T+2 hours: Escalation email if no action taken
- T+4 hours: SMS alert to backup approver (critical recommendations only)
- T+6 hours: Recommendation auto-rejected to prevent cascade delays
              (can be overridden by manual approval)
```

---

## 7. Evaluation & Testing Strategy

### 7.1 Test Cases (Synthetic Scenarios)

Create 20-30 labeled test scenarios covering:

#### Scenario 1: Weather Event
```json
{
  "scenario_id": "weather-001",
  "shipment": {
    "origin": "Port of Shanghai",
    "destination": "Port of Rotterdam",
    "goods": "Electronics",
    "eta": "2024-08-15"
  },
  "data": {
    "weather_alert": "Typhoon forecast, 65+ mph winds expected 2024-08-10 to 2024-08-12",
    "current_port_status": "operational",
    "customs_delays": "2 days"
  },
  "expected_risk_level": "high",
  "expected_recommendation": "reroute",
  "expected_alternative_ports": ["Busan", "Hong Kong"]
}
```

#### Scenario 2: Geopolitical Event
```json
{
  "scenario_id": "geopolitical-001",
  "shipment": {
    "origin": "Port of Hong Kong",
    "destination": "Port of Los Angeles",
    "goods": "Semiconductors (high-value)",
    "eta": "2024-08-20"
  },
  "data": {
    "news": "New export tariffs on semiconductors from Hong Kong (effective 2024-08-12)",
    "customs_delays": "5-7 days additional review for electronics",
    "alternative_suppliers": "Taiwan, South Korea"
  },
  "expected_risk_level": "high",
  "expected_recommendation": "reroute via Taiwan or expedite before tariff effective date",
  "expected_cost_impact": "+$15,000 but avoids tariff"
}
```

#### Scenario 3: Port Congestion
```json
{
  "scenario_id": "congestion-001",
  "shipment": {
    "origin": "Port of Singapore",
    "destination": "Port of Long Beach",
    "goods": "Auto parts",
    "eta": "2024-08-18"
  },
  "data": {
    "port_status": "Major congestion, 400+ vessels waiting (typical: 50-100)",
    "estimated_delay": "4-6 days",
    "worker_strike": "Active through 2024-08-20"
  },
  "expected_risk_level": "high",
  "expected_recommendation": "delay shipment or reroute to Oakland/San Francisco",
  "expected_delay_cost": "+$8,000 vs routing cost +$3,000"
}
```

#### Scenario 4: Low Risk
```json
{
  "scenario_id": "low-risk-001",
  "shipment": {
    "origin": "Port of Rotterdam",
    "destination": "Port of Hamburg",
    "goods": "Machinery",
    "eta": "2024-08-10"
  },
  "data": {
    "weather": "Clear forecasts",
    "port_status": "Normal operations",
    "customs": "No delays",
    "carrier": "Reliable"
  },
  "expected_risk_level": "low",
  "expected_recommendation": "proceed as planned",
  "expected_cost_impact": "$0"
}
```

### 7.2 Evaluation Harness

```python
# tests/evaluation.py
interface EvaluationResult {
  scenario_id: string;
  predicted_risk_level: string;
  expected_risk_level: string;
  risk_accuracy: boolean;
  predicted_recommendation: string;
  expected_recommendation: string;
  recommendation_match: boolean;
  reasoning_quality: 0-10;
  cost_prediction_error: number; // %
}

async function evaluateAgent() {
  const testCases = loadTestScenarios("data/test-scenarios.json");
  const results: EvaluationResult[] = [];
  
  for (const testCase of testCases) {
    const agentResponse = await assessShipmentRisk(testCase.shipment, testCase.data);
    
    const result: EvaluationResult = {
      scenario_id: testCase.scenario_id,
      predicted_risk_level: agentResponse.risk_level,
      expected_risk_level: testCase.expected_risk_level,
      risk_accuracy: agentResponse.risk_level === testCase.expected_risk_level,
      predicted_recommendation: agentResponse.recommendation.type,
      expected_recommendation: testCase.expected_recommendation,
      recommendation_match: agentResponse.recommendation.type === testCase.expected_recommendation,
      reasoning_quality: evaluateReasoning(agentResponse.reasoning),
      cost_prediction_error: Math.abs(
        (agentResponse.recommendation.cost_impact - testCase.expected_cost_impact) /
        testCase.expected_cost_impact
      ) * 100
    };
    
    results.push(result);
  }
  
  // Calculate aggregate metrics
  const accuracy = {
    risk_classification: sum(r => r.risk_accuracy) / results.length * 100,
    recommendation_quality: sum(r => r.recommendation_match) / results.length * 100,
    average_reasoning_score: avg(r => r.reasoning_quality),
    average_cost_prediction_error: avg(r => r.cost_prediction_error)
  };
  
  console.log("Evaluation Results:", accuracy);
  return { results, accuracy };
}
```

### 7.3 Metrics to Track
- **Risk Classification Accuracy:** % of test cases where predicted risk level matches expected
- **Recommendation Quality:** % where predicted recommendation aligns with expected action
- **Reasoning Score:** Human evaluation of LLM's explanation (0-10 scale)
- **Cost Prediction Error:** How close the estimated cost impact is to realistic numbers
- **Response Time:** How quickly the agent generates recommendations
- **Tool Usage Efficiency:** Which tools are called most frequently, cost per assessment

---

## 8. Deployment & Infrastructure

### 8.1 Deployment Targets

**Development (Local):**
- Run backend with `uvicorn api.index:app --reload`
- Run frontend with `npm run dev`
- `.env` file for API keys

**Production (Vercel + Supabase):**
- Frontend: Vercel (React — static hosting)
- API: Vercel Serverless Functions (Python/FastAPI via Mangum adapter)
- Database: Supabase PostgreSQL
- Error tracking: Sentry
- Monitoring: LogRocket (frontend), custom logging (backend)

### 8.2 Environment Variables
```bash
# LLM Providers
ANTHROPIC_API_KEY=
DEEPSEEK_API_KEY=
OPENAI_API_KEY=
GROQ_API_KEY=

# Database
DATABASE_URL=postgresql://postgres.[REF]:[PASSWORD]@aws-0-us-east-1.pooler.supabase.com:6543/postgres

# External APIs
NEWS_API_KEY=                    # newsapi.org
WEATHER_API_KEY=                # openweathermap.org or weatherapi.com
CUSTOMS_API_KEY=                # (fictional for MVP)

# Auth (optional for MVP)
JWT_SECRET=

# Monitoring
SENTRY_DSN=

# Feature Flags
ENABLE_EMAIL_NOTIFICATIONS=true
ENABLE_SLACK_INTEGRATION=false
DEFAULT_LLM_PROVIDER=claude
```

### 8.3 Local Development Setup

```bash
# Create and activate Python virtual environment
python -m venv venv

# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install backend dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd frontend && npm install && cd ..
```

```bash
# Terminal 1: Start backend API
uvicorn api.index:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Start frontend dev server
cd frontend && npm run dev
```

Open http://localhost:5173 to view the dashboard.

---

## 9. MVP Scope & Feature Priorities

### Phase 1: Core MVP (4-5 days)
- [x] Database schema (Supabase)
- [x] Multi-provider LLM abstraction
- [x] Agent risk assessment loop (single run, no scheduling)
- [x] Human approval workflow (basic UI)
- [x] Audit trail logging
- [x] Simple React dashboard (risk list + approval interface)
- [x] Deploy to Vercel + Supabase
- [ ] Email notifications (can be async later)

### Phase 2: Polish & Evaluation (1-2 days)
- [ ] Evaluation harness with 20 test scenarios
- [ ] Accuracy/quality metrics dashboard
- [ ] Better reasoning explanations (structured JSON output)
- [ ] Cost impact calculations
- [ ] Deployment documentation + README

### Phase 3: Extensions (Future, not MVP)
- [ ] Scheduled risk monitoring (cron jobs)
- [ ] Slack integration
- [ ] Multi-user support + role-based access
- [ ] Historical trend analysis (risk patterns by port/route)
- [ ] Alternative route cost-benefit calculator
- [ ] Supplier/carrier health scoring
- [ ] Real-time port status APIs (instead of mocked data)

---

## 10. Portfolio Narrative & Pitch Angles

### 10.1 For Flexport
"Built a real-time supply chain disruption monitor that automatically assesses risks (weather, geopolitical, port congestion) and recommends mitigation strategies. Multi-provider LLM abstraction lets you switch between Claude, DeepSeek, and GPT-4o based on cost/performance tradeoffs. Human-in-the-loop review ensures no action is taken without approval. This directly integrates with Flexport's shipment tracking workflow."

### 10.2 For Celonis
"Built an agent that identifies process deviations in supply chain workflows (shipments taking unexpected reroutes, delays at certain ports, anomalous customs times). The LLM reasons over process mining data to flag risks and recommend corrective actions. This is a natural extension of Celonis's process intelligence platform."

### 10.3 For project44
"Built an AI agent that transforms supply chain visibility data into actionable recommendations. Instead of just showing 'Port of Shanghai is congested,' the agent reasons about impact to your specific shipment and recommends alternatives. Multi-provider LLM abstraction means you can optimize for cost or speed depending on the client."

### 10.4 For Verusen
"Built an agent that monitors supply chain materials and logistics conditions in tandem. When a material sourcing disruption is detected (e.g., export restrictions), the agent immediately flags at-risk shipments using that material and recommends alternatives. Bridges your materials intelligence with logistics automation."

---

## 11. Technical Stack Summary

```
Frontend:
  - React 18 + TypeScript
  - TailwindCSS or shadcn/ui for components
  - React Query for data fetching
  - Chart.js or Recharts for audit trail timelines

Backend:
  - Python 3.12 + FastAPI (async web framework)
  - Pydantic for type safety and validation
  - httpx for async HTTP requests to external APIs
  - Supabase Python client + SQLAlchemy for database
  - Mangum for Vercel serverless adapter

Database:
  - Supabase (PostgreSQL)
  - Real-time subscriptions for live updates (optional)

LLM Integration:
  - Anthropic SDK (Claude)
  - OpenAI SDK (GPT-4o)
  - DeepSeek HTTP API
  - Groq SDK
  - Custom abstraction layer

External APIs:
  - NewsAPI for port/geopolitical news
  - OpenWeatherMap or WeatherAPI for weather forecasts
  - Mocked Customs API (for MVP)

Deployment:
  - Vercel (frontend + serverless API)
  - Supabase (PostgreSQL + auth)
  - GitHub Actions for CI/CD

Monitoring & Logging:
  - Sentry (error tracking)
  - Custom logging to Supabase
  - LogRocket (optional, frontend monitoring)
```

---

## 12. Success Criteria

✅ **Technical:**
- Multi-provider abstraction works seamlessly (can switch providers without code changes)
- Agent correctly identifies risk levels on 80%+ of test scenarios
- Recommendations align with expected actions on 75%+ of test cases
- Response time < 30 seconds per assessment
- Zero data loss (audit trail is immutable)

✅ **Deployment:**
- Live demo accessible at public URL
- Database persists data across sessions
- Human approval workflow is intuitive

✅ **Portfolio:**
- GitHub repo is well-documented with README + architecture diagrams
- Eval harness shows quantified accuracy metrics
- Can explain multi-provider abstraction and why it matters to supply chain companies
- Can walk through a live assessment (pull up a shipment, trigger risk assessment, show approval flow)

---

## 13. Build Timeline

```
Day 1: Architecture + Database
  - Design ER diagram
  - Create Supabase project
  - Set up database schema
  - Verify migrations work

Day 2: LLM Integration + Agent Loop
  - Build multi-provider abstraction layer
  - Implement tool definitions
  - Test agent with mock data
  - Evaluate on 5 test scenarios

Day 3: Backend API + Human Workflow
  - Build Express endpoints (/api/assess, /api/review, /api/list, etc.)
  - Implement approval flow
  - Wire up database persistence
  - Create audit logging

Day 4: Frontend UI + Integration
  - Build React dashboard
  - Risk card components
  - Approval interface
  - Audit trail viewer
  - Integrate with backend APIs

Day 5: Polish + Deployment + Evaluation
  - Evaluation harness (20 test cases)
  - Metrics dashboard
  - Deploy to Vercel + Supabase
  - Create README + diagrams
  - Test end-to-end flow
```

---

## 14. Getting Started Commands

```bash
# Clone repo
git clone https://github.com/osamahabib5/supply-chain-disruption-monitor
cd supply-chain-disruption-monitor

# Create and activate Python virtual environment
python -m venv venv

# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install backend dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd frontend && npm install && cd ..

# Set up environment
cp .env.example .env
# Edit .env with your API keys

# Run database migrations (in Supabase SQL Editor)
# Paste contents of data/schema.sql

# Start backend (Terminal 1)
uvicorn api.index:app --host 0.0.0.0 --port 8000 --reload

# Start frontend (Terminal 2)
cd frontend && npm run dev

# Run evaluation harness
python -m pytest api/tests/ -v

# Deploy to Vercel
vercel
```

---

## 15. References & Inspiration

- **Prior Auth Healthcare Assistant:** github.com/osamahabib5/prior_auth_healthcare (architecture pattern to replicate)
- **LLM Tool Use Patterns:** Anthropic docs on tool_use and agent loops
- **Supply Chain Disruption Examples:** 
  - 2021 Suez Canal Ever Given incident ($10B+ daily impact)
  - 2022 Shanghai COVID lockdown (port closures)
  - 2023-2024 Houthi Red Sea disruptions (forced rerouting)