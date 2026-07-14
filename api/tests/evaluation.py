"""
Evaluation harness for supply chain risk assessment agent.
Tests the agent against labeled scenarios and measures accuracy.
"""
import json
import asyncio
import logging
from pathlib import Path
from dataclasses import dataclass, field

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class EvaluationResult:
    scenario_id: str
    predicted_risk_level: str
    expected_risk_level: str
    risk_accuracy: bool
    predicted_recommendation: str
    expected_recommendation: str
    recommendation_match: bool
    reasoning_quality: int = 0  # 0-10
    cost_prediction_error: float = 0.0
    errors: list[str] = field(default_factory=list)


def load_test_scenarios() -> list[dict]:
    """Load test scenarios from JSON file."""
    scenarios_path = Path(__file__).parent.parent.parent / "data" / "test_scenarios.json"
    with open(scenarios_path, "r") as f:
        return json.load(f)


def evaluate_reasoning_quality(reasoning: str) -> int:
    """Simple heuristic to evaluate reasoning quality."""
    if not reasoning:
        return 0
    score = 5  # baseline
    if len(reasoning) > 50:
        score += 1
    if "because" in reasoning.lower() or "due to" in reasoning.lower():
        score += 1
    if any(word in reasoning.lower() for word in ["weather", "port", "congestion", "delay", "route"]):
        score += 1
    if len(reasoning) > 200:
        score += 1
    return min(score, 10)


async def run_evaluation(provider: str = "deepseek") -> dict:
    """
    Run the full evaluation harness against all test scenarios.

    Returns aggregate accuracy metrics.
    """
    from api.services.agent_loop import assess_shipment_risk

    test_cases = load_test_scenarios()
    results: list[EvaluationResult] = []

    logger.info(f"Running evaluation with {len(test_cases)} scenarios using {provider}...")

    for i, scenario in enumerate(test_cases):
        logger.info(f"  [{i+1}/{len(test_cases)}] {scenario['scenario_id']}")

        # Build shipment dict from scenario
        shipment = {
            "shipment_id": scenario["scenario_id"],
            "origin_port": scenario["shipment"]["origin"],
            "destination_port": scenario["shipment"]["destination"],
            "goods_type": scenario["shipment"]["goods"],
            "cargo_weight_kg": 25000,
            "origin_country": "",
            "destination_country": "",
            "shipping_line": "Test Line",
            "estimated_arrival": scenario["shipment"].get("eta"),
            "status": "in_transit",
        }

        try:
            assessment = await assess_shipment_risk(
                shipment=shipment,
                llm_provider=provider,
                store_results=False,
            )

            # Evaluate risk level accuracy
            expected_risk = scenario.get("expected_risk_level", "low")
            predicted_risk = assessment.get("risk_level", "low")
            risk_accurate = predicted_risk == expected_risk

            # Evaluate recommendation match (fuzzy)
            expected_rec = scenario.get("expected_recommendation", "")
            predicted_rec = assessment.get("recommendation_type", "")
            rec_match = _fuzzy_recommendation_match(predicted_rec, expected_rec)

            # Evaluate reasoning
            reasoning_score = evaluate_reasoning_quality(assessment.get("reasoning", ""))

            # Cost prediction error
            expected_cost = 0
            cost_str = scenario.get("expected_cost_impact", "$0")
            try:
                # Crude parsing
                cost_str = cost_str.replace("$", "").replace(",", "").split()[0]
                expected_cost = float(cost_str)
            except (ValueError, IndexError):
                expected_cost = 0

            cost_error = abs(
                abs(assessment.get("estimated_cost_impact", 0)) - abs(expected_cost)
            ) / max(abs(expected_cost), 1) * 100

            results.append(EvaluationResult(
                scenario_id=scenario["scenario_id"],
                predicted_risk_level=predicted_risk,
                expected_risk_level=expected_risk,
                risk_accuracy=risk_accurate,
                predicted_recommendation=predicted_rec,
                expected_recommendation=expected_rec,
                recommendation_match=rec_match,
                reasoning_quality=reasoning_score,
                cost_prediction_error=round(cost_error, 1),
            ))

        except Exception as e:
            logger.error(f"    Failed: {e}")
            results.append(EvaluationResult(
                scenario_id=scenario["scenario_id"],
                predicted_risk_level="error",
                expected_risk_level=scenario.get("expected_risk_level", "low"),
                risk_accuracy=False,
                predicted_recommendation="error",
                expected_recommendation=scenario.get("expected_recommendation", ""),
                recommendation_match=False,
                reasoning_quality=0,
                cost_prediction_error=100,
                errors=[str(e)],
            ))

    # Calculate aggregates
    total = len(results)
    if total == 0:
        return {"error": "No results"}

    accuracy = {
        "total_scenarios": total,
        "risk_classification_accuracy_pct": round(
            sum(1 for r in results if r.risk_accuracy) / total * 100, 1
        ),
        "recommendation_quality_pct": round(
            sum(1 for r in results if r.recommendation_match) / total * 100, 1
        ),
        "average_reasoning_score": round(
            sum(r.reasoning_quality for r in results) / total, 1
        ),
        "average_cost_prediction_error_pct": round(
            sum(r.cost_prediction_error for r in results) / total, 1
        ),
        "errors": [r.errors for r in results if r.errors],
    }

    # Per-scenario breakdown
    accuracy["scenario_results"] = [
        {
            "id": r.scenario_id,
            "risk_match": r.risk_accuracy,
            "rec_match": r.recommendation_match,
            "reasoning": r.reasoning_quality,
            "cost_error_pct": r.cost_prediction_error,
        }
        for r in results
    ]

    logger.info(f"Evaluation complete:")
    logger.info(f"  Risk Classification Accuracy: {accuracy['risk_classification_accuracy_pct']}%")
    logger.info(f"  Recommendation Quality: {accuracy['recommendation_quality_pct']}%")
    logger.info(f"  Avg Reasoning Score: {accuracy['average_reasoning_score']}/10")
    logger.info(f"  Avg Cost Error: {accuracy['average_cost_prediction_error_pct']}%")

    return accuracy


def _fuzzy_recommendation_match(predicted: str, expected: str) -> bool:
    """Fuzzy match recommendation types."""
    predicted_lower = predicted.lower()
    expected_lower = expected.lower()

    # Direct match
    if predicted_lower == expected_lower:
        return True

    # Partial match
    keywords_map = {
        "reroute": ["reroute", "via", "alternative"],
        "delay": ["delay", "wait", "postpone", "hold"],
        "expedite": ["expedite", "rush", "fast", "quick"],
        "proceed": ["proceed", "continue", "normal", "as planned"],
        "escalate": ["escalate", "urgent", "critical"],
    }

    for rec_type, keywords in keywords_map.items():
        if rec_type in expected_lower:
            return any(kw in predicted_lower for kw in keywords)

    return False


# ─── CLI Entry Point ────────────────────────────────────────

if __name__ == "__main__":
    import sys

    provider = sys.argv[1] if len(sys.argv) > 1 else "deepseek"
    result = asyncio.run(run_evaluation(provider))
    print("\n" + "=" * 60)
    print("EVALUATION RESULTS")
    print("=" * 60)
    print(json.dumps(result, indent=2, default=str))
