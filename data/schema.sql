-- =============================================
-- Supply Chain Disruption Monitor — Database Schema
-- Run in Supabase SQL Editor
-- =============================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ─── Shipments ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS shipments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    shipment_id VARCHAR UNIQUE NOT NULL,
    origin_port VARCHAR NOT NULL,
    destination_port VARCHAR NOT NULL,
    origin_country VARCHAR,
    destination_country VARCHAR,
    goods_type VARCHAR,
    cargo_weight_kg NUMERIC,
    shipping_line VARCHAR,
    estimated_departure DATE,
    estimated_arrival DATE,
    status VARCHAR DEFAULT 'in_transit',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- ─── Risk Assessments ──────────────────────────────────────
CREATE TABLE IF NOT EXISTS risk_assessments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    shipment_id UUID REFERENCES shipments(id) ON DELETE CASCADE,
    assessment_timestamp TIMESTAMP DEFAULT NOW(),
    risk_level VARCHAR CHECK (risk_level IN ('low', 'medium', 'high', 'critical')),
    risk_score NUMERIC(3,1),
    risk_factors JSONB,
    llm_provider VARCHAR,
    llm_response JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- ─── Recommendations ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS recommendations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    risk_assessment_id UUID REFERENCES risk_assessments(id) ON DELETE SET NULL,
    shipment_id UUID REFERENCES shipments(id) ON DELETE CASCADE,
    recommendation_type VARCHAR,
    recommendation_text TEXT,
    alternative_routes JSONB,
    estimated_cost_impact NUMERIC,
    approved_by_user_id UUID,
    approval_status VARCHAR DEFAULT 'pending',
    approval_timestamp TIMESTAMP,
    approval_notes TEXT,
    executed BOOLEAN DEFAULT FALSE,
    execution_timestamp TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- ─── Audit Logs ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    action_type VARCHAR NOT NULL,
    shipment_id UUID REFERENCES shipments(id) ON DELETE SET NULL,
    user_id UUID,
    user_email VARCHAR,
    action_details JSONB,
    timestamp TIMESTAMP DEFAULT NOW(),
    ip_address VARCHAR,
    status VARCHAR DEFAULT 'completed'
);

-- ─── Users ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR UNIQUE NOT NULL,
    name VARCHAR NOT NULL,
    role VARCHAR,
    department VARCHAR,
    can_approve_recommendations BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- ─── Indexes ───────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_shipments_status ON shipments(status);
CREATE INDEX IF NOT EXISTS idx_shipments_shipment_id ON shipments(shipment_id);
CREATE INDEX IF NOT EXISTS idx_risk_assessments_shipment ON risk_assessments(shipment_id);
CREATE INDEX IF NOT EXISTS idx_risk_assessments_created ON risk_assessments(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_recommendations_status ON recommendations(approval_status);
CREATE INDEX IF NOT EXISTS idx_recommendations_shipment ON recommendations(shipment_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_shipment ON audit_logs(shipment_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp DESC);

-- ─── Seed Data: Users ──────────────────────────────────────
INSERT INTO users (email, name, role, department, can_approve_recommendations) VALUES
    ('manager@company.com', 'Sarah Chen', 'manager', 'operations', true),
    ('admin@company.com', 'Alex Rodriguez', 'admin', 'logistics', true),
    ('viewer@company.com', 'Jordan Taylor', 'viewer', 'procurement', false)
ON CONFLICT (email) DO NOTHING;

-- ─── Seed Data: Sample Shipments ───────────────────────────
INSERT INTO shipments (shipment_id, origin_port, destination_port, origin_country, destination_country, goods_type, cargo_weight_kg, shipping_line, estimated_departure, estimated_arrival, status) VALUES
    ('SH-2024-07-001', 'Port of Shanghai', 'Port of Rotterdam', 'China', 'Netherlands', 'Electronics', 45000, 'Maersk Line', '2024-07-15', '2024-08-15', 'in_transit'),
    ('SH-2024-07-002', 'Port of Hong Kong', 'Port of Los Angeles', 'China', 'USA', 'Semiconductors', 12000, 'COSCO Shipping', '2024-07-18', '2024-08-05', 'in_transit'),
    ('SH-2024-07-003', 'Port of Singapore', 'Port of Long Beach', 'Singapore', 'USA', 'Auto Parts', 32000, 'Hapag-Lloyd', '2024-07-20', '2024-08-18', 'in_transit'),
    ('SH-2024-07-004', 'Port of Rotterdam', 'Port of Hamburg', 'Netherlands', 'Germany', 'Machinery', 28000, 'MSC', '2024-07-14', '2024-07-17', 'in_transit')
ON CONFLICT (shipment_id) DO NOTHING;
