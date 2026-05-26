"""
wallet_scanner.py — Multi-wallet, multi-chain balance & token scanner.
Scans ETH balance, ERC-20 tokens, and recent transaction count for eligibility scoring.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Optional

from web3 import Web3

import config

logger = logging.getLogger("airdrop-intel.scanner")

# ─── ERC-20 ABI (minimal: balanceOf + decimals + symbol) ───
ERC20_ABI = [
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "type": "function",
    },
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "type": "function",
    },
    {
        "constant": True,
        "inputs": [],
        "name": "symbol",
        "outputs": [{"name": "", "type": "string"}],
        "type": "function",
    },
]

# ─── Popular tokens per chain ───
POPULAR_TOKENS = {
    "ethereum": [
        ("0xdAC17F958D2ee523a2206206994597C13D831ec7", "USDT"),
        ("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", "USDC"),
        ("0x6B175474E89094C44Da98b954EedeAC495271d0F", "DAI"),
        ("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2", "WETH"),
        ("0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599", "WBTC"),
    ],
    "arbitrum": [
        ("0xaf88d065e77c8cC2239327C5EDb3A432268e5831", "USDC"),
        ("0xfd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9", "USDT"),
        ("0x82af49447d8a07e3bd95bd0d56f35241523fbab1", "WETH"),
    ],
    "base": [
        ("0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", "USDC"),
        ("0x4200000000000000000000000000000000000006", "WETH"),
    ],
    "polygon": [
        ("0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174", "USDC"),
        ("0xc2132D05D31c914a87C6611C10748AEb04B58e8F", "USDT"),
        ("0x7ceB23fD6bC0adD59E62ac25578270cFf1b9f619", "WETH"),
    ],
    "bsc": [
        ("0x55d398326f99059fF775485246999027B3197955", "USDT"),
        ("0x8AC76a51cc950d9822D68b83fE1Ad97B32Cd580d", "USDC"),
        ("0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c", "WBNB"),
    ],
}


@dataclass
class TokenBalance:
    symbol: str
    address: str
    balance: float
    raw: int
    decimals: int


@dataclass
class WalletScanResult:
    label: str
    address: str
    chain: str
    eth_balance: float
    eth_value_usd: float  # placeholder, needs price API
    tokens: list[TokenBalance] = field(default_factory=list)
    tx_count: int = 0
    eligibility_score: int = 0  # 0-100
    error: Optional[str] = None


def _get_w3(chain: str) -> Web3:
    rpc_url = config.RPC_CHAINS.get(chain, config.ETHEREUM_RPC)
    w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 15}))
    return w3


def _calc_eligibility(eth_bal: float, token_count: int, tx_count: int) -> int:
    """Simple eligibility score 0-100 based on wallet activity."""
    score = 0
    # ETH balance (0-30 pts)
    if eth_bal >= 1.0:
        score += 30
    elif eth_bal >= 0.1:
        score += 20
    elif eth_bal >= 0.01:
        score += 10
    elif eth_bal > 0:
        score += 5

    # Token diversity (0-30 pts)
    score += min(token_count * 6, 30)

    # Transaction count (0-40 pts)
    if tx_count >= 500:
        score += 40
    elif tx_count >= 100:
        score += 30
    elif tx_count >= 50:
        score += 20
    elif tx_count >= 10:
        score += 10
    elif tx_count > 0:
        score += 5

    return min(score, 100)


async def scan_wallet(wallet: dict, chains: list[str] | None = None) -> list[WalletScanResult]:
    """Scan a single wallet across multiple chains."""
    chains = chains or config.SCAN_CHAINS
    address = Web3.to_checksum_address(wallet["address"])
    results = []

    for chain in chains:
        try:
            w3 = _get_w3(chain)
            result = WalletScanResult(
                label=wallet["label"],
                address=address,
                chain=chain,
                eth_balance=0.0,
                eth_value_usd=0.0,
            )

            # ETH balance
            bal_wei = w3.eth.get_balance(address)
            result.eth_balance = float(w3.from_wei(bal_wei, "ether"))

            # Token balances
            tokens = POPULAR_TOKENS.get(chain, [])
            for token_addr, symbol in tokens:
                try:
                    contract = w3.eth.contract(
                        address=Web3.to_checksum_address(token_addr),
                        abi=ERC20_ABI,
                    )
                    raw_bal = contract.functions.balanceOf(address).call()
                    decimals = contract.functions.decimals().call()
                    if raw_bal > 0:
                        result.tokens.append(TokenBalance(
                            symbol=symbol,
                            address=token_addr,
                            balance=raw_bal / (10 ** decimals),
                            raw=raw_bal,
                            decimals=decimals,
                        ))
                except Exception as e:
                    logger.debug(f"Token {symbol} scan error: {e}")

            # Tx count (nonce as proxy)
            try:
                result.tx_count = w3.eth.get_transaction_count(address)
            except Exception:
                result.tx_count = 0

            # Eligibility score
            result.eligibility_score = _calc_eligibility(
                result.eth_balance, len(result.tokens), result.tx_count
            )

            results.append(result)

        except Exception as e:
            logger.error(f"Scan error {wallet['label']} on {chain}: {e}")
            results.append(WalletScanResult(
                label=wallet["label"],
                address=address,
                chain=chain,
                eth_balance=0,
                eth_value_usd=0,
                error=str(e),
            ))

    return results


async def scan_all_wallets(chains: list[str] | None = None) -> dict[str, list[WalletScanResult]]:
    """Scan all configured wallets. Returns {wallet_label: [WalletScanResult]}."""
    tasks = []
    for label, wallet in config.WALLETS.items():
        tasks.append(scan_wallet(wallet, chains))

    all_results = await asyncio.gather(*tasks, return_exceptions=True)

    scan_map = {}
    for (label, _), results in zip(config.WALLETS.items(), all_results):
        if isinstance(results, Exception):
            logger.error(f"Wallet {label} scan failed: {results}")
            scan_map[label] = [WalletScanResult(
                label=label,
                address=config.WALLETS[label]["address"],
                chain="unknown",
                eth_balance=0,
                eth_value_usd=0,
                error=str(results),
            )]
        else:
            scan_map[label] = results

    return scan_map


def format_scan_summary(scan_map: dict[str, list[WalletScanResult]]) -> str:
    """Format scan results into a readable Telegram message."""
    lines = ["🔍 **Multi-Wallet Scan Report**\n"]

    total_eth = 0.0
    total_tokens = 0
    total_score = 0
    wallet_count = 0

    for label, results in scan_map.items():
        wallet_count += 1
        lines.append(f"**{label}** (`{results[0].address[:6]}...{results[0].address[-4:]}`)")

        for r in results:
            if r.error:
                lines.append(f"  ❌ {r.chain}: {r.error[:50]}")
                continue

            total_eth += r.eth_balance
            total_tokens += len(r.tokens)
            total_score += r.eligibility_score

            emoji = "🟢" if r.eligibility_score >= 60 else "🟡" if r.eligibility_score >= 30 else "🔴"
            lines.append(f"  {emoji} {r.chain.title()}: {r.eth_balance:.4f} ETH | Score: {r.eligibility_score}/100")

            if r.tokens:
                token_str = ", ".join(f"{t.symbol}: {t.balance:,.2f}" for t in r.tokens[:5])
                lines.append(f"     💰 {token_str}")

        lines.append("")

    avg_score = total_score // max(wallet_count, 1)
    lines.append(f"📊 **Summary**: {wallet_count} wallets | {total_eth:.4f} ETH | {total_tokens} tokens | Avg Score: {avg_score}/100")

    return "\n".join(lines)


if __name__ == "__main__":
    async def main():
        results = await scan_all_wallets()
        print(format_scan_summary(results))

    asyncio.run(main())
