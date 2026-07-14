"""
Main agent loop for supply chain risk assessment.
"""
import json
import logging
from datetime import datetime
from typing import Any

from api.config import get_settings
from api.services.llm_service import (
    call_llm, LLMRequest, LLMResponse, ToolDefinition, parse_json_from_response
)
from api.services.tools import TOOL_REGISTRY, TOOL_DEFINITIONS

logger = logging.getLogger(__name__)
settings = get_settings()

# ─── Agent System Prompt ────────────────────────────────────

AGENT_SYSTEM_PROMPT = """You are a supply chain risk assessment agent. Your job is to analyze supply chain conditions for active shipments and recommend mitigation strategies.

You have access to tools that provide real-time data on weather, news, customs, and shipment logistics. Use these tools to build a comprehensive risk picture, then generate recommendations that minimize supply chain disruption.

Your assessment should consider:
1. Weather events (hurricanes, typhoons, heavy snow) that could delay ports
2. Geopolitical events (tariffs, port strikes, sanctions) that impact routing
3. Customs/port congestion that delays clearance
4. Supplier/carrier status (bankruptcies, service changes)
5. Alternative routing options and their cost/time tradeoffs

Always show your reasoning: explain which factors contributed to your risk score and why you're recommending a specific action.

Be concise, specific, and data-driven.

You MUST format your final response as valid JSON with this exact structure:
{
  "risk_level": "low|medium|high|critical",
  "risk_score": 0.0,
  "risk_factors": {
    "weather": 0.0,
    "geopolitical": 0.0,
    "customs": 0.0,
    "port_congestion": 0.0,
    "supplier": 0.0
  },
  "recommendation_type": "proceed|reroute|delay|expedite|escalate",
  "recommendation_text": "Detailed actionable recommendation",
  "alternative_routes": [
    {"port": "Port Name", "eta": "YYYY-MM-DD", "additional_days": 0, "cost_impact": 0}
  ],
  "estimated_cost_impact": 0,
  "reasoning": "Step-by-step reasoning explaining the assessment"
}
"""


# ─── Agent Loop ─────────────────────────────────────────────

async def assess_shipment_risk(
    shipment: dict,
    llm_provider: str | None = None,
    store_results: bool = True,
) -> dict:
    """
    Main agent loop: assess risk for a shipment and generate recommendation.

    Args:
        shipment: Dictionary with shipment data (id, origin_port, destination_port, etc.)
        llm_provider: LLM provider to use (claude, deepseek, gpt4o, groq)
        store_results: If True, stores results in database via callback

    Returns:
        Assessment result dictionary with risk level, score, recommendation, etc.
    """
    provider = llm_provider or settings.default_llm_provider
    logger.info(f"Starting risk assessment for shipment {shipment.get('shipment_id')} using {provider}")

    # Step 1: Gather data from tools
    tool_results = await _gather_shipment_data(shipment)

    # Step 2: Build LLM context
    context = {
        "shipment": {
            "shipment_id": shipment.get("shipment_id"),
            "origin_port": shipment.get("origin_port"),
            "destination_port": shipment.get("destination_port"),
            "origin_country": shipment.get("origin_country"),
            "destination_country": shipment.get("destination_country"),
            "goods_type": shipment.get("goods_type"),
            "cargo_weight_kg": shipment.get("cargo_weight_kg"),
            "shipping_line": shipment.get("shipping_line"),
            "estimated_arrival": shipment.get("estimated_arrival"),
            "status": shipment.get("status", "in_transit"),
        },
        "tool_data": tool_results,
        "current_timestamp": datetime.utcnow().isoformat(),
    }

    # Step 3: Call LLM
    user_message = f"""Assess supply chain risk for the following shipment and recommend mitigation strategies.

Shipment Details:
- ID: {shipment.get('shipment_id')}
- Route: {shipment.get('origin_port')} → {shipment.get('destination_port')}
- Goods: {shipment.get('goods_type', 'General')}
- Weight: {shipment.get('cargo_weight_kg', 'Unknown')} kg
- Shipping Line: {shipment.get('shipping_line', 'Unknown')}

Data gathered from tools:
{json.dumps(tool_results, indent=2, default=str)}

Based on this data, provide a comprehensive risk assessment. Use the EXACT JSON format specified in your system prompt.
Respond ONLY with valid JSON, no other text."""

    # Build tool definitions
    tools = [ToolDefinition(**td) for td in TOOL_DEFINITIONS]

    llm_request = LLMRequest(
        system_prompt=AGENT_SYSTEM_PROMPT,
        user_message=user_message,
        tools=tools,
        provider=provider,
    )

    # Step 4: Get LLM response (with potential tool use loop)
    llm_response = await _run_agent_with_tools(llm_request, shipment)

    # Step 5: Parse response
    assessment = parse_json_from_response(llm_response.content)

    if not assessment:
        logger.warning("Failed to parse JSON from LLM response, using fallback")
        assessment = _fallback_assessment(shipment, tool_results, provider)

    # Step 6: Build result
    result = {
        "shipment_id": shipment.get("shipment_id"),
        "risk_level": assessment.get("risk_level", "low"),
        "risk_score": float(assessment.get("risk_score", 0)),
        "risk_factors": assessment.get("risk_factors", {}),
        "recommendation_type": assessment.get("recommendation_type", "proceed"),
        "recommendation_text": assessment.get("recommendation_text", ""),
        "alternative_routes": assessment.get("alternative_routes", []),
        "estimated_cost_impact": float(assessment.get("estimated_cost_impact", 0)),
        "reasoning": assessment.get("reasoning", ""),
        "llm_provider": provider,
        "llm_response_raw": llm_response.raw_response,
        "tool_data": tool_results,
        "cost_usd": llm_response.cost_usd,
        "awaiting_approval": True,
    }

    logger.info(f"Assessment complete: risk_level={result['risk_level']}, score={result['risk_score']}")
    return result


async def _gather_shipment_data(shipment: dict) -> dict:
    """Gather all relevant data for a shipment from tools."""
    origin_port = shipment.get("origin_port", "")
    destination_port = shipment.get("destination_port", "")
    destination_country = shipment.get("destination_country", "")
    goods_type = shipment.get("goods_type", "general")
    cargo_weight = float(shipment.get("cargo_weight_kg", 0))
    origin_country = shipment.get("origin_country", "")

    # Determine regions
    origin_region = _get_region(origin_country or origin_port)
    destination_region = _get_region(destination_country or destination_port)

    results = {}

    # Fetch news alerts
    try:
        results["news_alerts"] = await TOOL_REGISTRY["fetch_news_alerts"](
            origin_port=origin_port,
            destination_country=destination_country or "Unknown",
            goods_type=goods_type,
        )
    except Exception as e:
        logger.error(f"Failed to fetch news: {e}")
        results["news_alerts"] = {"error": str(e)}

    # Fetch weather
    try:
        results["weather"] = await TOOL_REGISTRY["fetch_weather_data"](
            port_name=origin_port,
            forecast_days=5,
        )
    except Exception as e:
        logger.error(f"Failed to fetch weather: {e}")
        results["weather"] = {"error": str(e)}

    # Check customs
    try:
        results["customs"] = await TOOL_REGISTRY["check_customs_delays"](
            destination_port=destination_port,
            goods_type=goods_type,
            destination_country=destination_country or "",
        )
    except Exception as e:
        logger.error(f"Failed to check customs: {e}")
        results["customs"] = {"error": str(e)}

    # Fetch supplier alternatives
    try:
        results["suppliers"] = await TOOL_REGISTRY["fetch_supplier_status"](
            origin_region=origin_region,
            destination_region=destination_region,
            goods_type=goods_type,
        )
    except Exception as e:
        logger.error(f"Failed to fetch suppliers: {e}")
        results["suppliers"] = {"error": str(e)}

    # Calculate route alternatives
    try:
        results["routes"] = await TOOL_REGISTRY["calculate_route_alternatives"](
            origin_port=origin_port,
            destination_port=destination_port,
            cargo_weight_kg=cargo_weight,
            goods_type=goods_type,
        )
    except Exception as e:
        logger.error(f"Failed to calculate routes: {e}")
        results["routes"] = {"error": str(e)}

    return results


async def _run_agent_with_tools(
    llm_request: LLMRequest, shipment: dict, max_tool_rounds: int = 5
) -> LLMResponse:
    """
    Run the LLM agent with a tool-use loop.
    If the LLM responds with tool calls, execute them and feed results back.
    """
    for round_num in range(max_tool_rounds):
        response = await call_llm(llm_request)

        # If no tool calls, return the response
        if not response.tool_calls:
            return response

        # Process tool calls
        logger.info(f"Agent requested {len(response.tool_calls)} tool calls (round {round_num + 1})")

        tool_results = []
        for tool_call in response.tool_calls:
            tool_name = tool_call.get("name", "")
            tool_input = tool_call.get("input", {})

            if tool_name in TOOL_REGISTRY:
                try:
                    result = await TOOL_REGISTRY[tool_name](**tool_input)
                    tool_results.append({
                        "tool_call_id": tool_call.get("id", ""),
                        "name": tool_name,
                        "result": result,
                    })
                except Exception as e:
                    tool_results.append({
                        "tool_call_id": tool_call.get("id", ""),
                        "name": tool_name,
                        "error": str(e),
                    })
            else:
                tool_results.append({
                    "tool_call_id": tool_call.get("id", ""),
                    "name": tool_name,
                    "error": f"Unknown tool: {tool_name}",
                })

        # Feed tool results back to LLM
        llm_request.user_message += f"\n\nTool results:\n{json.dumps(tool_results, indent=2, default=str)}"
        llm_request.tools = []  # Don't need tools anymore, we already ran them

    # Max rounds exceeded
    logger.warning(f"Max tool rounds ({max_tool_rounds}) exceeded")
    return response


def _fallback_assessment(shipment: dict, tool_data: dict, provider: str) -> dict:
    """Generate a fallback assessment when LLM response parsing fails."""
    # Derive risk from tool data
    risk_score = 0.0
    risk_factors = {"weather": 0.0, "geopolitical": 0.0, "customs": 0.0, "port_congestion": 0.0, "supplier": 0.0}

    # Weather risk
    weather = tool_data.get("weather", {})
    if weather.get("threshold_exceeded"):
        risk_factors["weather"] = 7.0
        risk_score = max(risk_score, 7.0)

    # News risk
    news = tool_data.get("news_alerts", {})
    severity_map = {"critical": 9.0, "high": 7.0, "medium": 4.0, "low": 1.0}
    news_severity = news.get("overall_severity", "low")
    risk_factors["geopolitical"] = severity_map.get(news_severity, 1.0)
    risk_score = max(risk_score, risk_factors["geopolitical"])

    # Customs/congestion risk
    customs = tool_data.get("customs", {})
    if customs.get("port_congestion_level") == "high":
        risk_factors["port_congestion"] = 7.0
    elif customs.get("port_congestion_level") == "medium":
        risk_factors["port_congestion"] = 4.0
    else:
        risk_factors["port_congestion"] = 1.0
    risk_score = max(risk_score, risk_factors["port_congestion"])

    delay_days = customs.get("total_estimated_delay_days", 0)
    if delay_days > 5:
        risk_factors["customs"] = 8.0
    elif delay_days > 3:
        risk_factors["customs"] = 5.0
    else:
        risk_factors["customs"] = 2.0
    risk_score = max(risk_score, risk_factors["customs"])

    # Determine risk level
    if risk_score >= 7.0:
        risk_level = "high"
    elif risk_score >= 4.0:
        risk_level = "medium"
    else:
        risk_level = "low"

    # Recommendation
    if risk_level == "high":
        rec_type = "reroute"
        rec_text = "High risk detected. Recommend rerouting to avoid delays."
    elif risk_level == "medium":
        rec_type = "expedite"
        rec_text = "Moderate risk. Consider expediting or monitoring closely."
    else:
        rec_type = "proceed"
        rec_text = "Low risk. Proceed as planned."

    return {
        "risk_level": risk_level,
        "risk_score": round(risk_score, 1),
        "risk_factors": risk_factors,
        "recommendation_type": rec_type,
        "recommendation_text": rec_text,
        "alternative_routes": [],
        "estimated_cost_impact": 0,
        "reasoning": f"Fallback assessment generated for {provider}. Risk derived from tool data heuristics.",
    }


def _get_region(location: str) -> str:
    """Map a port/country to a region."""
    region_map = {
        "china": "East Asia",
        "shanghai": "East Asia",
        "hong kong": "East Asia",
        "japan": "East Asia",
        "south korea": "East Asia",
        "taiwan": "East Asia",
        "singapore": "Southeast Asia",
        "vietnam": "Southeast Asia",
        "thailand": "Southeast Asia",
        "malaysia": "Southeast Asia",
        "netherlands": "Europe",
        "rotterdam": "Europe",
        "germany": "Europe",
        "hamburg": "Europe",
        "usa": "North America",
        "united states": "North America",
        "long beach": "North America",
        "los angeles": "North America",
    }
    location_lower = location.lower()
    for key, region in region_map.items():
        if key in location_lower:
            return region
    return "Global"
