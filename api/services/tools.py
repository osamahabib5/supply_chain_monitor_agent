"""
Tool definitions for the supply chain risk assessment agent.
Each tool represents an external data source or calculation.
"""
import random
import logging
from datetime import datetime, timedelta
from typing import Any

logger = logging.getLogger(__name__)


# ─── Tool: Fetch News Alerts ────────────────────────────────

async def fetch_news_alerts(
    origin_port: str,
    destination_country: str,
    goods_type: str = "general",
    days_back: int = 7,
) -> dict:
    """
    Search recent news for supply chain disruptions (port strikes, natural disasters,
    geopolitical events, sanctions).

    In production, this would call NewsAPI or similar. For MVP, returns realistic mock data.
    """
    logger.info(f"Tool: fetch_news_alerts(origin={origin_port}, dest={destination_country})")

    # Mock news data based on ports/countries
    mock_news = {
        "Shanghai": [
            {
                "title": "Typhoon warning issued for Shanghai port region",
                "severity": "high",
                "published": (datetime.utcnow() - timedelta(days=1)).isoformat(),
                "source": "Maritime Executive",
                "summary": "Category 3 typhoon expected to make landfall within 48 hours. Port operations likely suspended.",
            }
        ],
        "Rotterdam": [
            {
                "title": "Rotterdam port operating at normal capacity",
                "severity": "low",
                "published": (datetime.utcnow() - timedelta(days=2)).isoformat(),
                "source": "Port of Rotterdam Authority",
                "summary": "No significant disruptions reported. Wait times averaging 4-6 hours.",
            }
        ],
        "Long Beach": [
            {
                "title": "Long Beach port faces labour negotiations",
                "severity": "medium",
                "published": (datetime.utcnow() - timedelta(days=3)).isoformat(),
                "source": "Reuters",
                "summary": "Dockworker union negotiations ongoing. Potential for work slowdowns starting next week.",
            }
        ],
        "Singapore": [
            {
                "title": "Singapore Strait traffic normal despite regional tensions",
                "severity": "low",
                "published": (datetime.utcnow() - timedelta(days=1)).isoformat(),
                "source": "Straits Times",
                "summary": "Shipping lanes operating normally. No disruptions reported.",
            }
        ],
        "Hong Kong": [
            {
                "title": "New export tariffs on semiconductors from Hong Kong announced",
                "severity": "high",
                "published": (datetime.utcnow() - timedelta(days=2)).isoformat(),
                "source": "Bloomberg",
                "summary": "Effective next week, electronics exports face additional 15% tariff. Industry groups push back.",
            }
        ],
    }

    # Default news if port not in mock data
    default_news = [
        {
            "title": f"General shipping conditions at {origin_port}",
            "severity": "low",
            "published": (datetime.utcnow() - timedelta(days=1)).isoformat(),
            "source": "Global Shipping News",
            "summary": "No major disruptions reported in this region.",
        }
    ]

    # Extract port city name for matching
    port_city = origin_port.replace("Port of ", "").split(",")[0].strip()

    # Find matching news
    news_items = []
    for key, items in mock_news.items():
        if key.lower() in port_city.lower() or key.lower() in destination_country.lower():
            news_items.extend(items)

    if not news_items:
        news_items = default_news

    # Add destination-specific news
    for key, items in mock_news.items():
        if key.lower() in destination_country.lower():
            news_items.extend(items)

    return {
        "origin_port": origin_port,
        "destination_country": destination_country,
        "articles_found": len(news_items),
        "articles": news_items,
        "overall_severity": _max_severity(news_items),
        "queried_at": datetime.utcnow().isoformat(),
    }


# ─── Tool: Fetch Weather Data ───────────────────────────────

async def fetch_weather_data(
    port_name: str,
    forecast_days: int = 5,
    alert_thresholds: dict | None = None,
) -> dict:
    """
    Get weather forecasts for ports along shipping route.

    In production, this would call OpenWeatherMap API. For MVP, returns mock data.
    """
    logger.info(f"Tool: fetch_weather_data(port={port_name}, days={forecast_days})")

    thresholds = alert_thresholds or {"wind_speed_mph": 40, "precipitation_mm": 50}

    # Mock weather based on port
    port_weather = {
        "Shanghai": {
            "condition": "Typhoon warning",
            "wind_speed_mph": 65,
            "precipitation_mm": 120,
            "wave_height_m": 6.5,
            "temperature_c": 28,
            "alerts": ["Typhoon Category 3 approaching", "Port closure likely in 24-48 hours"],
            "forecast": [
                {"date": (datetime.utcnow() + timedelta(days=i)).strftime("%Y-%m-%d"),
                 "condition": "Stormy" if i < 3 else "Improving",
                 "wind_mph": 65 - i * 15,
                 "rain_mm": 120 - i * 30}
                for i in range(forecast_days)
            ],
        },
        "Rotterdam": {
            "condition": "Clear",
            "wind_speed_mph": 15,
            "precipitation_mm": 5,
            "wave_height_m": 1.2,
            "temperature_c": 18,
            "alerts": [],
            "forecast": [
                {"date": (datetime.utcnow() + timedelta(days=i)).strftime("%Y-%m-%d"),
                 "condition": "Clear" if i < 4 else "Light rain",
                 "wind_mph": 12 + i * 2,
                 "rain_mm": 2 + i * 5}
                for i in range(forecast_days)
            ],
        },
        "Long Beach": {
            "condition": "Partly cloudy",
            "wind_speed_mph": 20,
            "precipitation_mm": 0,
            "wave_height_m": 1.8,
            "temperature_c": 22,
            "alerts": [],
            "forecast": [
                {"date": (datetime.utcnow() + timedelta(days=i)).strftime("%Y-%m-%d"),
                 "condition": "Partly cloudy",
                 "wind_mph": 18 + i * 2,
                 "rain_mm": i * 2}
                for i in range(forecast_days)
            ],
        },
    }

    port_city = port_name.replace("Port of ", "").split(",")[0].strip()
    weather = port_weather.get(port_city, {
        "condition": "Clear",
        "wind_speed_mph": 12,
        "precipitation_mm": 3,
        "wave_height_m": 1.0,
        "temperature_c": 20,
        "alerts": [],
        "forecast": [
            {"date": (datetime.utcnow() + timedelta(days=i)).strftime("%Y-%m-%d"),
             "condition": "Clear",
             "wind_mph": 10 + i * 2,
             "rain_mm": i * 3}
            for i in range(forecast_days)
        ],
    })

    # Check against thresholds
    exceeded_thresholds = []
    if weather["wind_speed_mph"] > thresholds["wind_speed_mph"]:
        exceeded_thresholds.append(f"Wind speed {weather['wind_speed_mph']}mph exceeds threshold {thresholds['wind_speed_mph']}mph")
    if weather["precipitation_mm"] > thresholds["precipitation_mm"]:
        exceeded_thresholds.append(f"Precipitation {weather['precipitation_mm']}mm exceeds threshold {thresholds['precipitation_mm']}mm")

    return {
        "port": port_name,
        "forecast_days": forecast_days,
        "current_condition": weather["condition"],
        "wind_speed_mph": weather["wind_speed_mph"],
        "precipitation_mm": weather["precipitation_mm"],
        "wave_height_m": weather["wave_height_m"],
        "alerts": weather["alerts"],
        "threshold_exceeded": len(exceeded_thresholds) > 0,
        "threshold_details": exceeded_thresholds,
        "forecast": weather["forecast"],
        "queried_at": datetime.utcnow().isoformat(),
    }


# ─── Tool: Check Customs Delays ─────────────────────────────

async def check_customs_delays(
    destination_port: str,
    goods_type: str = "general",
    destination_country: str = "",
) -> dict:
    """
    Check customs clearance delays and congestion at destination port.

    In production, would call customs/port authority APIs. For MVP, returns mock data.
    """
    logger.info(f"Tool: check_customs_delays(port={destination_port}, goods={goods_type})")

    # Goods-type specific delay factors
    goods_delay_factors = {
        "electronics": {"avg_delay_days": 2, "inspection_probability": 0.15, "notes": "Electronics face additional screening for export control compliance"},
        "perishables": {"avg_delay_days": 1, "inspection_probability": 0.20, "notes": "Perishable goods get priority but face health/safety inspections"},
        "chemicals": {"avg_delay_days": 3, "inspection_probability": 0.30, "notes": "Hazardous material classification requires additional documentation"},
        "semiconductors": {"avg_delay_days": 3, "inspection_probability": 0.25, "notes": "High-value electronics face export control and tariff review"},
        "auto parts": {"avg_delay_days": 1.5, "inspection_probability": 0.10, "notes": "Standard customs processing with occasional safety checks"},
        "machinery": {"avg_delay_days": 2, "inspection_probability": 0.12, "notes": "Heavy machinery may require additional safety certifications"},
    }

    factor = goods_delay_factors.get(goods_type.lower(), goods_delay_factors["electronics"])

    # Port-specific congestion
    port_congestion = {
        "Long Beach": {"level": "high", "vessels_waiting": 400, "avg_wait_days": 5},
        "Rotterdam": {"level": "low", "vessels_waiting": 25, "avg_wait_days": 1},
        "Shanghai": {"level": "medium", "vessels_waiting": 120, "avg_wait_days": 2},
        "Singapore": {"level": "low", "vessels_waiting": 30, "avg_wait_days": 1},
        "Hamburg": {"level": "low", "vessels_waiting": 15, "avg_wait_days": 0.5},
    }

    port_city = destination_port.replace("Port of ", "").split(",")[0].strip()
    congestion = port_congestion.get(port_city, {"level": "low", "vessels_waiting": 20, "avg_wait_days": 1})

    total_estimated_delay = factor["avg_delay_days"] + congestion["avg_wait_days"]

    return {
        "destination_port": destination_port,
        "goods_type": goods_type,
        "customs_clearance_days": factor["avg_delay_days"],
        "inspection_probability": factor["inspection_probability"],
        "goods_notes": factor["notes"],
        "port_congestion_level": congestion["level"],
        "vessels_waiting": congestion["vessels_waiting"],
        "avg_port_wait_days": congestion["avg_wait_days"],
        "total_estimated_delay_days": total_estimated_delay,
        "queried_at": datetime.utcnow().isoformat(),
    }


# ─── Tool: Fetch Supplier Status ────────────────────────────

async def fetch_supplier_status(
    origin_region: str,
    destination_region: str,
    goods_type: str = "general",
    time_constraint_days: int = 14,
) -> dict:
    """
    Check alternative suppliers, carriers, or ports if current routing is blocked.

    In production, would query supplier database. For MVP, returns mock data.
    """
    logger.info(f"Tool: fetch_supplier_status(origin={origin_region}, dest={destination_region})")

    # Mock alternative suppliers/routes
    alternatives = {
        "Southeast Asia": {
            "electronics": [
                {"supplier": "TechSupply Asia (Singapore)", "lead_time_days": 5, "reliability": 0.92, "cost_premium_pct": 8},
                {"supplier": "GlobalParts Ltd (Taiwan)", "lead_time_days": 7, "reliability": 0.95, "cost_premium_pct": 12},
            ],
            "semiconductors": [
                {"supplier": "ChipFab Taiwan", "lead_time_days": 10, "reliability": 0.97, "cost_premium_pct": 15},
                {"supplier": "SemiKorea (South Korea)", "lead_time_days": 8, "reliability": 0.94, "cost_premium_pct": 10},
            ],
        },
        "East Asia": {
            "electronics": [
                {"supplier": "Shenzhen Electronics Hub", "lead_time_days": 3, "reliability": 0.90, "cost_premium_pct": 5},
                {"supplier": "Tokyo Components Ltd", "lead_time_days": 6, "reliability": 0.96, "cost_premium_pct": 18},
            ],
            "auto parts": [
                {"supplier": "Osaka Auto Supply", "lead_time_days": 4, "reliability": 0.93, "cost_premium_pct": 7},
                {"supplier": "Busan Parts Corp", "lead_time_days": 5, "reliability": 0.91, "cost_premium_pct": 6},
            ],
        },
    }

    region_key = origin_region if origin_region in alternatives else "Southeast Asia"
    goods_alternatives = alternatives.get(region_key, {}).get(
        goods_type.lower(),
        [{"supplier": "Generic Supplier Co", "lead_time_days": 7, "reliability": 0.85, "cost_premium_pct": 10}]
    )

    return {
        "origin_region": origin_region,
        "destination_region": destination_region,
        "goods_type": goods_type,
        "time_constraint_days": time_constraint_days,
        "current_supplier_status": "operational",
        "alternative_suppliers": goods_alternatives,
        "recommended_alternative": goods_alternatives[0] if goods_alternatives else None,
        "queried_at": datetime.utcnow().isoformat(),
    }


# ─── Tool: Calculate Route Alternatives ─────────────────────

async def calculate_route_alternatives(
    origin_port: str,
    destination_port: str,
    cargo_weight_kg: float = 0,
    goods_type: str = "general",
    required_arrival_date: str = "",
    exclude_countries: list[str] | None = None,
) -> dict:
    """
    Calculate alternative shipping routes with cost/time tradeoffs.

    In production, would use logistics/routing APIs. For MVP, returns mock data.
    """
    logger.info(f"Tool: calculate_route_alternatives({origin_port} -> {destination_port})")

    exclude = exclude_countries or []

    # Mock routing data
    route_map = {
        ("Shanghai", "Rotterdam"): [
            {
                "route": "Direct (Suez Canal)",
                "transit_days": 30,
                "cost_usd": 15000 + (cargo_weight_kg * 0.5),
                "risk_level": "low",
                "stops": [],
                "notes": "Standard route via Suez Canal",
            },
            {
                "route": "Via Busan, South Korea",
                "transit_days": 32,
                "cost_usd": 13000 + (cargo_weight_kg * 0.45),
                "risk_level": "low",
                "stops": ["Busan"],
                "notes": "Adds 2 days but avoids Shanghai typhoon risk",
            },
            {
                "route": "Via Singapore",
                "transit_days": 35,
                "cost_usd": 14000 + (cargo_weight_kg * 0.48),
                "risk_level": "medium",
                "stops": ["Singapore"],
                "notes": "Longer route but reliable transshipment hub",
            },
        ],
        ("Shanghai", "Long Beach"): [
            {
                "route": "Direct (Pacific Crossing)",
                "transit_days": 14,
                "cost_usd": 12000 + (cargo_weight_kg * 0.6),
                "risk_level": "low",
                "stops": [],
                "notes": "Standard Pacific crossing",
            },
            {
                "route": "Via Oakland",
                "transit_days": 16,
                "cost_usd": 11500 + (cargo_weight_kg * 0.55),
                "risk_level": "low",
                "stops": ["Oakland"],
                "notes": "Alternative to avoid Long Beach congestion",
            },
        ],
        ("Hong Kong", "Los Angeles"): [
            {
                "route": "Direct (Pacific)",
                "transit_days": 13,
                "cost_usd": 11000 + (cargo_weight_kg * 0.5),
                "risk_level": "medium",
                "stops": [],
                "notes": "Subject to new tariff regulations",
            },
            {
                "route": "Via Taiwan (Keelung)",
                "transit_days": 15,
                "cost_usd": 12500 + (cargo_weight_kg * 0.52),
                "risk_level": "low",
                "stops": ["Keelung"],
                "notes": "Avoids HK tariff but adds 2 days transit",
            },
            {
                "route": "Via Busan → LA (expedited)",
                "transit_days": 17,
                "cost_usd": 16000 + (cargo_weight_kg * 0.70),
                "risk_level": "low",
                "stops": ["Busan"],
                "notes": "Expedited service, highest cost but guaranteed timeline",
            },
        ],
    }

    # Extract port city names
    origin_city = origin_port.replace("Port of ", "").split(",")[0].strip()
    dest_city = destination_port.replace("Port of ", "").split(",")[0].strip()

    routes = route_map.get((origin_city, dest_city), [
        {
            "route": f"Direct ({origin_city} → {dest_city})",
            "transit_days": 20,
            "cost_usd": 10000 + (cargo_weight_kg * 0.5),
            "risk_level": "low",
            "stops": [],
            "notes": "Standard direct route",
        },
        {
            "route": f"Via transshipment hub",
            "transit_days": 25,
            "cost_usd": 9000 + (cargo_weight_kg * 0.45),
            "risk_level": "low",
            "stops": ["Hub Port"],
            "notes": "Slower but more cost-effective",
        },
    ])

    # Filter out excluded countries
    filtered_routes = [
        r for r in routes
        if not any(excl.lower() in r["route"].lower() for excl in exclude)
    ]

    return {
        "origin_port": origin_port,
        "destination_port": destination_port,
        "cargo_weight_kg": cargo_weight_kg,
        "goods_type": goods_type,
        "available_routes": filtered_routes,
        "recommended_route": filtered_routes[0] if filtered_routes else None,
        "route_count": len(filtered_routes),
        "queried_at": datetime.utcnow().isoformat(),
    }


# ─── Tool Registry ──────────────────────────────────────────

TOOL_REGISTRY: dict[str, Any] = {
    "fetch_news_alerts": fetch_news_alerts,
    "fetch_weather_data": fetch_weather_data,
    "check_customs_delays": check_customs_delays,
    "fetch_supplier_status": fetch_supplier_status,
    "calculate_route_alternatives": calculate_route_alternatives,
}

TOOL_DEFINITIONS: list[dict] = [
    {
        "name": "fetch_news_alerts",
        "description": "Search recent news for supply chain disruptions (port strikes, natural disasters, geopolitical events, sanctions)",
        "input_schema": {
            "type": "object",
            "properties": {
                "origin_port": {"type": "string", "description": "Port of origin (e.g., 'Shanghai', 'Rotterdam')"},
                "destination_country": {"type": "string", "description": "Country of destination"},
                "goods_type": {"type": "string", "description": "Type of cargo (e.g., 'electronics', 'chemicals')"},
                "days_back": {"type": "integer", "description": "Search news from last N days (default 7)"},
            },
            "required": ["origin_port", "destination_country"],
        },
    },
    {
        "name": "fetch_weather_data",
        "description": "Get weather forecasts for ports along shipping route (hurricanes, storms, flooding risk)",
        "input_schema": {
            "type": "object",
            "properties": {
                "port_name": {"type": "string", "description": "Port name and country (e.g., 'Port of Shanghai, China')"},
                "forecast_days": {"type": "integer", "description": "Forecast horizon (1-14 days)"},
                "alert_thresholds": {
                    "type": "object",
                    "description": "Wind speed (mph), precipitation (mm)",
                    "properties": {
                        "wind_speed_mph": {"type": "integer"},
                        "precipitation_mm": {"type": "integer"},
                    },
                },
            },
            "required": ["port_name"],
        },
    },
    {
        "name": "check_customs_delays",
        "description": "Check customs clearance delays and congestion at destination port",
        "input_schema": {
            "type": "object",
            "properties": {
                "destination_port": {"type": "string", "description": "Port of destination"},
                "goods_type": {"type": "string", "description": "Type of cargo"},
                "destination_country": {"type": "string", "description": "Country of destination"},
            },
            "required": ["destination_port"],
        },
    },
    {
        "name": "fetch_supplier_status",
        "description": "Check alternative suppliers, carriers, or ports if current routing is blocked",
        "input_schema": {
            "type": "object",
            "properties": {
                "origin_region": {"type": "string", "description": "Region where cargo originates"},
                "destination_region": {"type": "string", "description": "Target destination region"},
                "goods_type": {"type": "string", "description": "Cargo type"},
                "time_constraint_days": {"type": "integer", "description": "Time constraint for alternatives"},
            },
            "required": ["origin_region", "destination_region"],
        },
    },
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
                    "description": "Countries to avoid (sanctions, strikes, etc.)",
                },
            },
            "required": ["origin_port", "destination_port"],
        },
    },
]


def _max_severity(articles: list[dict]) -> str:
    """Return the highest severity level from a list of articles."""
    severity_order = {"critical": 4, "high": 3, "medium": 2, "low": 1}
    max_sev = "low"
    max_val = 1
    for article in articles:
        sev = article.get("severity", "low")
        if severity_order.get(sev, 0) > max_val:
            max_val = severity_order[sev]
            max_sev = sev
    return max_sev
