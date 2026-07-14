"""
Database schema reference — documented table structures.
All queries use Supabase client (see database.py), not SQLAlchemy ORM.
These class definitions serve as schema documentation only.

To apply this schema, run data/schema.sql in your Supabase SQL Editor.
"""

# Table structures (for reference):

# ─── shipments ──────────────────────────────────────────────
# id                UUID PRIMARY KEY
# shipment_id       VARCHAR UNIQUE NOT NULL
# origin_port       VARCHAR NOT NULL
# destination_port  VARCHAR NOT NULL
# origin_country    VARCHAR
# destination_country VARCHAR
# goods_type        VARCHAR
# cargo_weight_kg   NUMERIC
# shipping_line     VARCHAR
# estimated_departure DATE
# estimated_arrival DATE
# status            VARCHAR DEFAULT 'in_transit'
# created_at        TIMESTAMP
# updated_at        TIMESTAMP

# ─── risk_assessments ───────────────────────────────────────
# id                  UUID PRIMARY KEY
# shipment_id         UUID → shipments(id)
# assessment_timestamp TIMESTAMP
# risk_level          VARCHAR (low|medium|high|critical)
# risk_score          NUMERIC(3,1)
# risk_factors        JSONB
# llm_provider        VARCHAR
# llm_response        JSONB
# created_at          TIMESTAMP

# ─── recommendations ────────────────────────────────────────
# id                  UUID PRIMARY KEY
# risk_assessment_id  UUID → risk_assessments(id)
# shipment_id         UUID → shipments(id)
# recommendation_type VARCHAR (reroute|delay|expedite|escalate)
# recommendation_text TEXT
# alternative_routes  JSONB
# estimated_cost_impact NUMERIC
# approved_by_user_id UUID
# approval_status     VARCHAR DEFAULT 'pending'
# approval_timestamp  TIMESTAMP
# approval_notes      TEXT
# executed            BOOLEAN
# execution_timestamp TIMESTAMP
# created_at          TIMESTAMP

# ─── audit_logs ─────────────────────────────────────────────
# id              UUID PRIMARY KEY
# action_type     VARCHAR NOT NULL
# shipment_id     UUID → shipments(id)
# user_id         UUID
# user_email      VARCHAR
# action_details  JSONB
# timestamp       TIMESTAMP
# ip_address      VARCHAR
# status          VARCHAR DEFAULT 'completed'

# ─── users ──────────────────────────────────────────────────
# id                        UUID PRIMARY KEY
# email                     VARCHAR UNIQUE NOT NULL
# name                      VARCHAR NOT NULL
# role                      VARCHAR
# department                VARCHAR
# can_approve_recommendations BOOLEAN
# created_at                TIMESTAMP
