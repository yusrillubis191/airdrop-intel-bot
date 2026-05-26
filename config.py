"""
config.py — Configuration loader for Airdrop Intelligence Bot
Reads from .env and existing credential files.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).parent / ".env")

# Also load hermes credentials
HERMES_ENV = Path.home() / ".hermes" / ".env"
WALLET_ENV = Path.home() / ".hermes" / "credentials" / "wallet.env"

def _load_wallet_env():
    """Parse KEY=VALUE from wallet.env"""
    wallets = {}
    if WALLET_ENV.exists():
        for line in WALLET_ENV.read_text().splitlines():
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                wallets[k.strip()] = v.strip()
    return wallets

_wallet_data = _load_wallet_env()

# ─── Telegram ───
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")  # owner chat ID

# ─── MiMo API ───
MIMO_API_KEY = os.getenv("MIMO_API_KEY", "")
MIMO_BASE_URL = os.getenv("MIMO_BASE_URL", "https://token-plan-sgp.xiaomimimo.com/v1")
MIMO_MODEL = os.getenv("MIMO_MODEL", "mimo-v2.5")

# ─── Wallets ───
WALLETS = {}

# Main wallet
main_addr = _wallet_data.get("WALLET_ADDRESS", "0x818f6E941E5AF4d532B05458E474775E9FF131b7")
main_pk = _wallet_data.get("PRIVATE_KEY", "")
WALLETS["main"] = {
    "label": "Main Wallet",
    "address": main_addr,
    "private_key": main_pk,
    "chain": "ethereum",
}

# Tuyul wallets
for i in range(1, 6):
    addr = _wallet_data.get(f"TUYUL{i}_ADDRESS", "")
    pk = _wallet_data.get(f"TUYUL{i}_PRIVATE_KEY", "")
    if addr:
        WALLETS[f"tuyul{i}"] = {
            "label": f"Tuyul {i}",
            "address": addr,
            "private_key": pk,
            "chain": "ethereum",
        }

# ─── RPC URLs ───
ETHEREUM_RPC = os.getenv("ETHEREUM_RPC_URL", "https://eth.llamarpc.com")
ARBITRUM_RPC = os.getenv("ARBITRUM_RPC_URL", "https://arb1.arbitrum.io/rpc")
BASE_RPC = os.getenv("BASE_RPC_URL", "https://mainnet.base.org")
POLYGON_RPC = os.getenv("POLYGON_RPC_URL", "https://polygon-rpc.com")
BSC_RPC = os.getenv("BSC_RPC_URL", "https://bsc-dataseed.binance.org")

RPC_CHAINS = {
    "ethereum": ETHEREUM_RPC,
    "arbitrum": ARBITRUM_RPC,
    "base": BASE_RPC,
    "polygon": POLYGON_RPC,
    "bsc": BSC_RPC,
}

# ─── Database ───
DB_PATH = Path(__file__).parent / "data" / "airdrops.db"

# ─── Scheduler ───
SCAN_INTERVAL_MINUTES = int(os.getenv("SCAN_INTERVAL_MINUTES", "60"))

# ─── Supported Chains for Scanning ───
SCAN_CHAINS = os.getenv("SCAN_CHAINS", "ethereum,arbitrum,base").split(",")
