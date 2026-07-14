"""
One-shot script: create tables + seed sample data into Supabase.
Run: venv/Scripts/python.exe data/seed_db.py
"""
import asyncio
import json
import os
import uuid
from datetime import datetime, timedelta
from dotenv import load_dotenv
import asyncpg

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL not set in .env")


async def main():
    print(f"Connecting to Supabase...")
    conn = await asyncpg.connect(DATABASE_URL, statement_cache_size=0)
    print("Connected.")

    # ─── Step 1: Create tables ──────────────────────────────
    print("\nCreating tables...")
    await conn.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    await conn.execute("""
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
        )
    """)

    await conn.execute("""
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
        )
    """)

    await conn.execute("""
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
        )
    """)

    await conn.execute("""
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
        )
    """)

    await conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            email VARCHAR UNIQUE NOT NULL,
            name VARCHAR NOT NULL,
            role VARCHAR,
            department VARCHAR,
            can_approve_recommendations BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)

    # ─── Indexes ────────────────────────────────────────────
    for idx_sql in [
        "CREATE INDEX IF NOT EXISTS idx_shipments_status ON shipments(status)",
        "CREATE INDEX IF NOT EXISTS idx_shipments_shipment_id ON shipments(shipment_id)",
        "CREATE INDEX IF NOT EXISTS idx_risk_assessments_shipment ON risk_assessments(shipment_id)",
        "CREATE INDEX IF NOT EXISTS idx_risk_assessments_created ON risk_assessments(created_at DESC)",
        "CREATE INDEX IF NOT EXISTS idx_recommendations_status ON recommendations(approval_status)",
        "CREATE INDEX IF NOT EXISTS idx_recommendations_shipment ON recommendations(shipment_id)",
        "CREATE INDEX IF NOT EXISTS idx_audit_logs_shipment ON audit_logs(shipment_id)",
        "CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp DESC)",
    ]:
        await conn.execute(idx_sql)

    print("Tables & indexes created.")

    # ─── Step 2: Seed users ─────────────────────────────────
    print("\nSeeding users...")
    users = [
        ("manager@company.com", "Sarah Chen", "manager", "operations", True),
        ("admin@company.com", "Alex Rodriguez", "admin", "logistics", True),
        ("viewer@company.com", "Jordan Taylor", "viewer", "procurement", False),
    ]
    for email, name, role, dept, can_approve in users:
        await conn.execute(
            """INSERT INTO users (email, name, role, department, can_approve_recommendations)
               VALUES ($1,$2,$3,$4,$5) ON CONFLICT (email) DO NOTHING""",
            email, name, role, dept, can_approve,
        )
    print(f"  {len(users)} users seeded.")

    # ─── Step 3: Seed shipments ─────────────────────────────
    print("\nSeeding shipments...")
    now = datetime.utcnow()
    shipments = [
        ("SH-2026-07-001", "Port of Shanghai", "Port of Rotterdam", "China", "Netherlands",
         "Electronics", 45000, "Maersk Line", now.date(), now.date() + timedelta(days=30), "in_transit"),
        ("SH-2026-07-002", "Port of Hong Kong", "Port of Los Angeles", "China", "USA",
         "Semiconductors", 12000, "COSCO Shipping", now.date(), now.date() + timedelta(days=18), "in_transit"),
        ("SH-2026-07-003", "Port of Singapore", "Port of Long Beach", "Singapore", "USA",
         "Auto Parts", 32000, "Hapag-Lloyd", now.date(), now.date() + timedelta(days=28), "in_transit"),
        ("SH-2026-07-004", "Port of Rotterdam", "Port of Hamburg", "Netherlands", "Germany",
         "Machinery", 28000, "MSC", now.date() - timedelta(days=1), now.date() + timedelta(days=3), "in_transit"),
        ("SH-2026-07-005", "Port of Busan", "Port of Rotterdam", "South Korea", "Netherlands",
         "Auto Parts", 18000, "HMM", now.date(), now.date() + timedelta(days=35), "in_transit"),
        ("SH-2026-07-006", "Port of Miami", "Port of Santos", "USA", "Brazil",
         "Perishables", 8000, "MSC", now.date() + timedelta(days=2), now.date() + timedelta(days=12), "in_transit"),
    ]

    shipment_ids = {}
    for (sid, orig, dest, oc, dc, goods, wt, line, dep, arr, status) in shipments:
        row = await conn.fetchrow(
            """INSERT INTO shipments (shipment_id, origin_port, destination_port, origin_country,
               destination_country, goods_type, cargo_weight_kg, shipping_line,
               estimated_departure, estimated_arrival, status)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)
               ON CONFLICT (shipment_id) DO UPDATE SET updated_at = NOW()
               RETURNING id""",
            sid, orig, dest, oc, dc, goods, str(wt), line, dep, arr, status,
        )
        shipment_ids[sid] = row["id"]
        print(f"  {sid} → {orig} → {dest}")

    # ─── Step 4: Seed sample risk assessments + recommendations ──
    print("\nSeeding risk assessments & recommendations...")
    sample_risks = [
        ("SH-2026-07-001", "high", 7.2,
         {"weather": 7.5, "geopolitical": 3.2, "customs": 2.0, "port_congestion": 2.1, "supplier": 1.0},
         "deepseek", "reroute",
         "Typhoon forecast at Shanghai. Recommend rerouting via Busan to avoid 5-7 day delay.",
         [{"port": "Busan", "eta": (now + timedelta(days=32)).isoformat()[:10], "additional_days": 2, "cost_impact": -5000}],
         -5000, "pending"),
        ("SH-2026-07-002", "high", 8.1,
         {"weather": 1.0, "geopolitical": 8.5, "customs": 3.5, "port_congestion": 1.0, "supplier": 2.0},
         "deepseek", "reroute",
         "New semiconductor export tariffs from Hong Kong. Reroute via Taiwan to avoid 15% tariff.",
         [{"port": "Keelung, Taiwan", "eta": (now + timedelta(days=20)).isoformat()[:10], "additional_days": 2, "cost_impact": -15000}],
         -15000, "pending"),
        ("SH-2026-07-003", "medium", 4.5,
         {"weather": 1.5, "geopolitical": 1.0, "customs": 2.0, "port_congestion": 7.0, "supplier": 1.0},
         "deepseek", "expedite",
         "Long Beach port congestion with 400+ vessels waiting. Consider expediting via Oakland.",
         [{"port": "Oakland", "eta": (now + timedelta(days=26)).isoformat()[:10], "additional_days": -2, "cost_impact": -4000}],
         -4000, "approved"),
        ("SH-2026-07-004", "low", 1.2,
         {"weather": 1.0, "geopolitical": 1.0, "customs": 1.0, "port_congestion": 1.0, "supplier": 1.0},
         "deepseek", "proceed",
         "No risks detected. Rotterdam-Hamburg route is clear. Proceed as planned.",
         [], 0, "approved"),
    ]

    for (sid, level, score, factors, provider, rec_type, rec_text, routes, cost, status) in sample_risks:
        ship_uuid = shipment_ids[sid]
        risk_id = str(uuid.uuid4())
        rec_id = str(uuid.uuid4())

        await conn.execute(
            """INSERT INTO risk_assessments (id, shipment_id, risk_level, risk_score, risk_factors,
               llm_provider, created_at)
               VALUES ($1,$2,$3,$4,$5::jsonb,$6,$7)""",
            risk_id, ship_uuid, level, str(score), json.dumps(factors), provider, now,
        )
        await conn.execute(
            """INSERT INTO recommendations (id, risk_assessment_id, shipment_id, recommendation_type,
               recommendation_text, alternative_routes, estimated_cost_impact, approval_status, created_at)
               VALUES ($1,$2,$3,$4,$5,$6::jsonb,$7,$8,$9)""",
            rec_id, risk_id, ship_uuid, rec_type, rec_text, json.dumps(routes), str(cost), status, now,
        )
        print(f"  {sid}: risk={level} ({score}/10) → {rec_type} [{status}]")

    # ─── Step 5: Seed audit logs ────────────────────────────
    print("\nSeeding audit logs...")
    audit_entries = [
        ("risk_assessed", shipment_ids["SH-2026-07-001"], "manager@company.com"),
        ("risk_assessed", shipment_ids["SH-2026-07-002"], "manager@company.com"),
        ("risk_assessed", shipment_ids["SH-2026-07-003"], "manager@company.com"),
        ("recommendation_approved", shipment_ids["SH-2026-07-003"], "manager@company.com"),
        ("risk_assessed", shipment_ids["SH-2026-07-004"], "manager@company.com"),
        ("recommendation_approved", shipment_ids["SH-2026-07-004"], "admin@company.com"),
    ]
    for action, ship_uuid, email in audit_entries:
        await conn.execute(
            """INSERT INTO audit_logs (id, action_type, shipment_id, user_email, action_details, timestamp, status)
               VALUES ($1,$2,$3,$4,$5::jsonb,$6,'completed')""",
            str(uuid.uuid4()), action, ship_uuid, email,
            json.dumps({"note": f"Sample {action} entry"}), now,
        )
    print(f"  {len(audit_entries)} audit log entries created.")

    await conn.close()
    print("\n✅ Database seeded successfully!")
    print(f"   {len(shipments)} shipments")
    print(f"   {len(users)} users")
    print(f"   {len(sample_risks)} risk assessments + recommendations")
    print(f"   {len(audit_entries)} audit log entries")


if __name__ == "__main__":
    asyncio.run(main())
