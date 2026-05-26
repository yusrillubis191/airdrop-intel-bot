"""
mimo_reasoner.py — MiMo-powered airdrop analysis engine.
Uses Xiaomi MiMo v2.5 via OpenAI-compatible API for long chain reasoning.
"""
from __future__ import annotations

import json
import logging
from typing import Optional

import httpx

import config

logger = logging.getLogger("airdrop-intel.mimo")


async def _call_mimo(
    messages: list[dict],
    temperature: float = 0.7,
    max_tokens: int = 2048,
    model: str | None = None,
) -> str:
    """Call MiMo API (OpenAI-compatible endpoint)."""
    model = model or config.MIMO_MODEL
    url = f"{config.MIMO_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {config.MIMO_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]


async def analyze_airdrop(
    airdrop_name: str,
    airdrop_info: str,
    wallet_data: str,
    chain: str = "ethereum",
) -> str:
    """
    Use MiMo to analyze an airdrop opportunity.
    Long chain reasoning: eligibility → requirements → strategy → risk.
    """
    system_prompt = """You are a crypto airdrop intelligence analyst. Your job is to provide deep, actionable analysis of airdrop opportunities.

For each airdrop, analyze using this chain of reasoning:
1. ELIGIBILITY CHECK — What are the requirements? Which wallet activities qualify?
2. REQUIREMENTS BREAKDOWN — Step-by-step what the user needs to do
3. STRATEGY OPTIMIZATION — How to maximize allocation across multiple wallets
4. RISK ASSESSMENT — Scam probability, gas cost, time investment vs reward
5. ACTION PLAN — Prioritized next steps with estimated timeline

Be specific, use real numbers when possible, and always consider the multi-wallet farming advantage.
Respond in Indonesian (casual) mixed with English crypto terms."""

    user_prompt = f"""Analyze this airdrop for our multi-wallet farming setup:

**Airdrop**: {airdrop_name}
**Info**: {airdrop_info}
**Target Chain**: {chain}

**Our Wallets**:
{wallet_data}

Provide comprehensive analysis with actionable steps."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    try:
        result = await _call_mimo(messages, temperature=0.3, max_tokens=2048)
        return result
    except Exception as e:
        logger.error(f"MiMo API error: {e}")
        return f"❌ MiMo analysis failed: {e}"


async def scan_opportunities(
    known_airdrops: list[dict],
    wallet_data: str,
) -> str:
    """
    Batch analyze multiple airdrops and rank by opportunity score.
    Multi-agent pattern: MiMo acts as the reasoning engine.
    """
    airdrop_list = "\n".join(
        f"- {a['name']}: {a.get('description', 'N/A')} (Chain: {a.get('chain', 'multi')})"
        for a in known_airdrops[:15]  # limit to avoid token overflow
    )

    system_prompt = """You are a crypto airdrop strategist. Given a list of airdrops and our wallet portfolio, provide:

1. PRIORITY RANKING — Sort airdrops by opportunity (potential value × probability)
2. TOP 3 ACTIONS — What to do RIGHT NOW for maximum impact
3. FARMING STRATEGY — How to use our 6 wallets optimally
4. DEADLINE ALERTS — Any time-sensitive actions needed

Be concise but thorough. Use bullet points. Mix Indonesian with English crypto terms."""

    user_prompt = f"""Our wallet portfolio:
{wallet_data}

Available airdrops to analyze:
{airdrop_list}

Rank them and give me the top action plan."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    try:
        result = await _call_mimo(messages, temperature=0.4, max_tokens=2048)
        return result
    except Exception as e:
        logger.error(f"MiMo batch analysis error: {e}")
        return f"❌ Batch analysis failed: {e}"


async def generate_claim_guide(
    airdrop_name: str,
    wallet_address: str,
    chain: str,
    requirements: str,
) -> str:
    """Generate step-by-step claim guide for a specific wallet."""
    system_prompt = """Generate a detailed step-by-step claim guide for a crypto airdrop.
Include:
- Exact URLs and contract interactions
- Gas cost estimates
- Common pitfalls to avoid
- Verification steps after claiming
Write in Indonesian with English technical terms."""

    user_prompt = f"""Generate claim guide:

**Airdrop**: {airdrop_name}
**Wallet**: {wallet_address}
**Chain**: {chain}
**Requirements**: {requirements}

Give me the exact steps to claim this airdrop."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    try:
        result = await _call_mimo(messages, temperature=0.2, max_tokens=1500)
        return result
    except Exception as e:
        logger.error(f"MiMo claim guide error: {e}")
        return f"❌ Guide generation failed: {e}"


async def risk_assessment(url_or_contract: str, chain: str = "ethereum") -> str:
    """Assess risk of an airdrop URL or contract address."""
    system_prompt = """You are a crypto security analyst. Assess the risk of this airdrop/contract.
Check for:
1. Contract verification status
2. Known scam patterns
3. Permission risks (unlimited approvals)
4. Social proof and community trust
5. Overall risk rating: SAFE / LOW / MEDIUM / HIGH / SCAM

Be direct and conservative. If unsure, err on the side of caution."""

    user_prompt = f"""Assess risk for:
**Target**: {url_or_contract}
**Chain**: {chain}

Give me a risk rating and brief explanation."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    try:
        result = await _call_mimo(messages, temperature=0.2, max_tokens=800)
        return result
    except Exception as e:
        logger.error(f"MiMo risk assessment error: {e}")
        return f"❌ Risk assessment failed: {e}"


async def quick_chat(message: str, wallet_context: str = "") -> str:
    """Free-form chat about crypto/airdrops with wallet context."""
    system_prompt = f"""You are a crypto airdrop farming assistant. Help with any crypto/airdrop questions.
{f'User wallet context: {wallet_context}' if wallet_context else ''}
Be helpful, concise, and mix Indonesian with English crypto terms."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": message},
    ]

    try:
        return await _call_mimo(messages, temperature=0.7, max_tokens=1024)
    except Exception as e:
        logger.error(f"MiMo chat error: {e}")
        return f"❌ Chat failed: {e}"
