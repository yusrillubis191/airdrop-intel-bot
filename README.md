# 🔍 Airdrop Intelligence Bot

**Multi-Wallet Crypto Airdrop Monitoring + MiMo AI Reasoning**

Telegram bot yang monitor airdrop eligibility untuk multiple wallets, dengan MiMo AI reasoning buat analyze, strategize, dan generate claim guides.

## 🚀 Features

- **Multi-Wallet Scanner** — Monitor 6+ wallets across Ethereum, Arbitrum, Base, Polygon, BSC
- **MiMo AI Reasoning** — Deep analysis of airdrop opportunities using Xiaomi MiMo v2.5
- **Eligibility Scoring** — Auto-score wallet eligibility (0-100) based on balance, tokens, tx count
- **Risk Assessment** — AI-powered scam detection for airdrop URLs and contracts
- **Claim Guide Generator** — Step-by-step claim instructions per wallet
- **Real-time Alerts** — Telegram notifications for new opportunities and deadlines
- **Free Chat** — Ask anything about crypto/airdrops, MiMo responds

## 📋 Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message |
| `/wallets` | List all wallets with balances |
| `/scan` | Full multi-wallet scan |
| `/airdrops` | List tracked airdrops |
| `/add Name \| chain \| desc` | Add new airdrop |
| `/analyze <name>` | Deep MiMo analysis |
| `/risk <url/contract>` | Risk assessment |
| `/guide <name>` | Claim guide generator |
| `/alerts` | View pending alerts |
| `/chat <message>` | Free crypto chat |
| `/status` | Bot stats |

## 🏗️ Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  Telegram    │────▶│  bot.py      │────▶│ MiMo API    │
│  User        │◀────│  (Handler)   │◀────│ (Reasoning) │
└─────────────┘     └──────┬───────┘     └─────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
        ┌──────────┐ ┌──────────┐ ┌──────────┐
        │ Wallet   │ │ Airdrop  │ │ Scan     │
        │ Scanner  │ │ DB       │ │ History  │
        └──────────┘ └──────────┘ └──────────┘
```

**Multi-Agent Pattern:**
1. **Wallet Scanner** — Collects on-chain data (balances, tokens, tx count)
2. **MiMo Reasoner** — Analyzes data with long chain reasoning
3. **Alert Generator** — Notifies user via Telegram

## ⚡ Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Configure .env
cp .env.example .env
# Edit .env with your Telegram bot token

# Run
python bot.py
```

## 🔧 Configuration

Copy `.env.example` to `.env` and fill in:

- `TELEGRAM_BOT_TOKEN` — Get from @BotFather
- `TELEGRAM_CHAT_ID` — Your Telegram user ID
- `MIMO_API_KEY` — Your Xiaomi MiMo TokenPlan API key

Wallets are auto-loaded from `~/.hermes/credentials/wallet.env`.

## 📊 How It Works

1. **Scan** — Bot checks all wallets across configured chains
2. **Score** — Each wallet gets an eligibility score (0-100)
3. **Analyze** — MiMo reasons about airdrop opportunities
4. **Alert** — Notifications sent to Telegram
5. **Act** — User gets step-by-step claim guides

## 🛡️ Security

- Private keys never leave the server
- API keys stored in `.env` (gitignored)
- No wallet signing in bot — read-only scanning only
- Risk assessment for suspicious URLs/contracts

## 📁 Project Structure

```
airdrop-intel-bot/
├── bot.py              # Telegram bot (main entry)
├── config.py           # Configuration loader
├── wallet_scanner.py   # Multi-chain wallet scanner
├── mimo_reasoner.py    # MiMo AI reasoning engine
├── airdrop_db.py       # SQLite database
├── requirements.txt    # Python dependencies
├── .env                # Environment variables
├── .env.example        # Example config
└── data/
    └── airdrops.db     # SQLite database (auto-created)
```

## 🤖 MiMo Integration

This project uses **Xiaomi MiMo v2.5** as the primary reasoning engine via the TokenPlan API. MiMo provides:

- **Long Chain Reasoning** — Multi-step analysis of airdrop eligibility
- **Multi-Agent Collaboration** — Scanner → Reasoner → Notifier pipeline
- **Indonesian + English** — Natural language mixed crypto terminology
- **Risk Assessment** — Scam detection and contract analysis

---

Built with ❤️ using Xiaomi MiMo v2.5 for the **MiMo Orbit 百万亿 Token Creator Incentive Program**
