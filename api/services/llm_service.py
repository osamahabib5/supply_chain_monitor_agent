"""
Multi-provider LLM abstraction layer.
Supports: Claude (Anthropic), DeepSeek, GPT-4o (OpenAI), Groq
"""
import json
import logging
from typing import Optional, Any
from dataclasses import dataclass, field
from enum import Enum

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from api.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class LLMProvider(str, Enum):
    CLAUDE = "claude"
    DEEPSEEK = "deepseek"
    GPT4O = "gpt4o"
    GROQ = "groq"


@dataclass
class ToolDefinition:
    """Definition of a tool that the LLM can call."""
    name: str
    description: str
    input_schema: dict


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
    raw_response: Any = None


# ─── Provider Configurations ────────────────────────────────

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


def get_api_key(provider: str) -> str:
    """Get the API key for a provider from environment."""
    key_map = {
        "claude": settings.anthropic_api_key,
        "deepseek": settings.deepseek_api_key,
        "gpt4o": settings.openai_api_key,
        "groq": settings.groq_api_key,
    }
    key = key_map.get(provider, "")
    if not key:
        raise ValueError(f"API key not configured for provider: {provider}")
    return key


# ─── Provider-Specific Request Builders ─────────────────────

def _build_deepseek_request(req: LLMRequest) -> dict:
    """Build a DeepSeek-compatible (OpenAI format) request."""
    messages = [
        {"role": "system", "content": req.system_prompt},
        {"role": "user", "content": req.user_message},
    ]
    body = {
        "model": PROVIDER_CONFIGS["deepseek"]["model"],
        "messages": messages,
        "temperature": req.temperature,
        "max_tokens": req.max_tokens,
        "stream": False,
    }
    if req.tools:
        body["tools"] = [_convert_tool_openai_format(t) for t in req.tools]
    return body


def _build_gpt4o_request(req: LLMRequest) -> dict:
    """Build an OpenAI GPT-4o request."""
    messages = [
        {"role": "system", "content": req.system_prompt},
        {"role": "user", "content": req.user_message},
    ]
    body = {
        "model": PROVIDER_CONFIGS["gpt4o"]["model"],
        "messages": messages,
        "temperature": req.temperature,
        "max_tokens": req.max_tokens,
    }
    if req.tools:
        body["tools"] = [_convert_tool_openai_format(t) for t in req.tools]
    return body


def _build_groq_request(req: LLMRequest) -> dict:
    """Build a Groq request."""
    messages = [
        {"role": "system", "content": req.system_prompt},
        {"role": "user", "content": req.user_message},
    ]
    body = {
        "model": PROVIDER_CONFIGS["groq"]["model"],
        "messages": messages,
        "temperature": req.temperature,
        "max_tokens": req.max_tokens,
    }
    return body


def _build_claude_request(req: LLMRequest) -> dict:
    """Build an Anthropic Claude request."""
    body = {
        "model": PROVIDER_CONFIGS["claude"]["model"],
        "max_tokens": req.max_tokens,
        "system": req.system_prompt,
        "messages": [{"role": "user", "content": req.user_message}],
    }
    if req.tools:
        body["tools"] = [_convert_tool_claude_format(t) for t in req.tools]
    return body


def _convert_tool_openai_format(tool: ToolDefinition) -> dict:
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.input_schema,
        },
    }


def _convert_tool_claude_format(tool: ToolDefinition) -> dict:
    return {
        "name": tool.name,
        "description": tool.description,
        "input_schema": tool.input_schema,
    }


# ─── Main LLM Call ──────────────────────────────────────────

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
async def call_llm(request: LLMRequest) -> LLMResponse:
    """
    Call the LLM with the given request.
    Automatically selects the correct provider and normalizes the response.
    """
    provider = request.provider
    if provider not in PROVIDER_CONFIGS:
        raise ValueError(f"Unknown provider: {provider}. Supported: {list(PROVIDER_CONFIGS.keys())}")

    config = PROVIDER_CONFIGS[provider]
    api_key = get_api_key(provider)
    logger.info(f"Calling LLM provider: {provider} (model: {config['model']})")

    if provider in ("deepseek", "gpt4o", "groq"):
        return await _call_openai_compatible(provider, config, api_key, request)
    elif provider == "claude":
        return await _call_claude(config, api_key, request)
    else:
        raise ValueError(f"Provider {provider} not implemented")


async def _call_openai_compatible(
    provider: str, config: dict, api_key: str, request: LLMRequest
) -> LLMResponse:
    """Call an OpenAI-compatible API (DeepSeek, GPT-4o, Groq)."""
    if provider == "deepseek":
        body = _build_deepseek_request(request)
    elif provider == "gpt4o":
        body = _build_gpt4o_request(request)
    else:
        body = _build_groq_request(request)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(config["base_url"], json=body, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    choice = data["choices"][0]
    message = choice.get("message", {})

    content = message.get("content", "")
    tool_calls = message.get("tool_calls", [])

    # Calculate costs
    usage = data.get("usage", {})
    input_tokens = usage.get("prompt_tokens", 0)
    output_tokens = usage.get("completion_tokens", 0)
    cost = (
        (input_tokens / 1000) * config["cost_per_1k_input"]
        + (output_tokens / 1000) * config["cost_per_1k_output"]
    )

    return LLMResponse(
        provider=provider,
        content=content,
        tool_calls=tool_calls,
        usage={"input_tokens": input_tokens, "output_tokens": output_tokens},
        cost_usd=round(cost, 6),
        raw_response=data,
    )


async def _call_claude(
    config: dict, api_key: str, request: LLMRequest
) -> LLMResponse:
    """Call the Anthropic Claude API."""
    body = _build_claude_request(request)

    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(config["base_url"], json=body, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    # Extract content from Claude response
    content_blocks = data.get("content", [])
    text_content = ""
    tool_calls = []

    for block in content_blocks:
        if block["type"] == "text":
            text_content += block.get("text", "")
        elif block["type"] == "tool_use":
            tool_calls.append({
                "id": block.get("id", ""),
                "name": block.get("name", ""),
                "input": block.get("input", {}),
            })

    usage = data.get("usage", {})
    input_tokens = usage.get("input_tokens", 0)
    output_tokens = usage.get("output_tokens", 0)
    cost = (
        (input_tokens / 1000) * config["cost_per_1k_input"]
        + (output_tokens / 1000) * config["cost_per_1k_output"]
    )

    return LLMResponse(
        provider="claude",
        content=text_content,
        tool_calls=tool_calls,
        usage={"input_tokens": input_tokens, "output_tokens": output_tokens},
        cost_usd=round(cost, 6),
        raw_response=data,
    )


def parse_json_from_response(content: str) -> dict:
    """Attempt to extract JSON from an LLM response string."""
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Try to find JSON block in the response
        import re
        json_match = re.search(r'\{[\s\S]*\}', content)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
    return {}
