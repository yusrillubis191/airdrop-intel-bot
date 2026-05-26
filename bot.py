"""
bot.py — Telegram Bot for Multi-Wallet Airdrop Intelligence.
Commands:
  /start     - Welcome message
  /wallets   - List all wallets with balances
  /scan      - Full multi-wallet scan
  /airdrops  - List tracked airdrops
  /add       - Add new airdrop to track
  /analyze   - Deep MiMo analysis of an airdrop
  /risk      - Risk assessment for URL/contract
  /alerts    - View pending alerts
  /guide     - Generate claim guide
  /chat      - Free chat about crypto
  /status    - Bot status & stats
"""
from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

from telegram import Update, BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

import config
import wallet_scanner
import mimo_reasoner
import airdrop_db

# ─── Logging ───
logging.basicConfig(
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("airdrop-intel.bot")

# ─── Init ───
db = airdrop_db.AirdropDB()
airdrop_db.seed_defaults(db)


def _wallet_summary() -> str:
    """Quick wallet context string for MiMo."""
    lines = []
    for label, w in config.WALLETS.items():
        lines.append(f"- {w['label']}: {w['address'][:10]}...{w['address'][-6:]}")
    return "\n".join(lines)


# ═══════════════════════ COMMAND HANDLERS ═══════════════════════


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 **Airdrop Intelligence Bot** 🔍\n\n"
        "Multi-wallet monitoring + MiMo AI reasoning\n\n"
        "**Commands:**\n"
        "/wallets — List semua wallet + balance\n"
        "/scan — Full scan semua wallet\n"
        "/airdrops — List tracked airdrops\n"
        "/add <name> | <chain> | <description> — Add airdrop\n"
        "/analyze <airdrop_name> — Deep MiMo analysis\n"
        "/risk <url_or_contract> — Risk assessment\n"
        "/guide <airdrop_name> — Claim guide\n"
        "/alerts — Pending alerts\n"
        "/chat <message> — Free crypto chat\n"
        "/status — Bot stats\n\n"
        f"**Wallets loaded:** {len(config.WALLETS)}\n"
        f"**Chains:** {', '.join(config.SCAN_CHAINS)}",
        parse_mode="Markdown",
    )


async def cmd_wallets(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔍 Scanning wallets...")

    scan_map = await wallet_scanner.scan_all_wallets()
    summary = wallet_scanner.format_scan_summary(scan_map)

    # Save to scan history
    for label, results in scan_map.items():
        for r in results:
            if not r.error:
                db.save_scan(label, r.chain, r.eth_balance,
                            len(r.tokens), r.tx_count, r.eligibility_score)

    # Telegram message limit
    if len(summary) > 4000:
        summary = summary[:4000] + "\n\n... (truncated)"

    await update.message.reply_text(summary, parse_mode="Markdown")


async def cmd_scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🚀 Full multi-wallet scan running...\nThis may take 30-60 seconds.")

    scan_map = await wallet_scanner.scan_all_wallets()
    summary = wallet_scanner.format_scan_summary(scan_map)

    # Save results
    for label, results in scan_map.items():
        for r in results:
            if not r.error:
                db.save_scan(label, r.chain, r.eth_balance,
                            len(r.tokens), r.tx_count, r.eligibility_score)

    # Check for notable findings
    notes = []
    for label, results in scan_map.items():
        for r in results:
            if r.eligibility_score >= 60:
                notes.append(f"✅ {label} on {r.chain}: Score {r.eligibility_score}/100 — HIGH eligibility")

    if notes:
        summary += "\n\n🎯 **Notable:**\n" + "\n".join(notes)

    if len(summary) > 4000:
        summary = summary[:4000] + "\n\n... (truncated)"

    await update.message.reply_text(summary, parse_mode="Markdown")


async def cmd_airdrops(update: Update, context: ContextTypes.DEFAULT_TYPE):
    airdrops = db.list_airdrops(status="active")

    if not airdrops:
        await update.message.reply_text("📭 No active airdrops tracked.\nUse /add to add one!")
        return

    lines = ["🎯 **Tracked Airdrops**\n"]
    for a in airdrops:
        emoji = "🔴" if a.priority >= 8 else "🟡" if a.priority >= 5 else "🟢"
        chain_emoji = {"ethereum": "⟠", "arbitrum": "🔵", "base": "🔷", "polygon": "🟣", "bsc": "🟡"}.get(a.chain, "⛓")
        lines.append(f"{emoji} **{a.name}** [{a.priority}/10]")
        lines.append(f"  {chain_emoji} {a.chain.title()} | {a.deadline or 'TBA'}")
        if a.estimated_value:
            lines.append(f"  💰 Est: {a.estimated_value}")
        lines.append("")

    lines.append(f"Total: {len(airdrops)} active | /analyze <name> for deep dive")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add airdrop: /add Name | chain | description | url (optional) | deadline (optional)"""
    text = update.message.text.replace("/add", "").strip()
    if not text:
        await update.message.reply_text(
            "Usage: `/add Name | chain | description | url | deadline`\n"
            "Example: `/add MegaETH | ethereum | L2 testnet | https://megaeth.com | TBA`",
            parse_mode="Markdown",
        )
        return

    parts = [p.strip() for p in text.split("|")]
    name = parts[0] if len(parts) > 0 else ""
    chain = parts[1] if len(parts) > 1 else "ethereum"
    desc = parts[2] if len(parts) > 2 else ""
    url = parts[3] if len(parts) > 3 else ""
    deadline = parts[4] if len(parts) > 4 else ""

    if not name:
        await update.message.reply_text("❌ Name is required!")
        return

    airdrop = airdrop_db.Airdrop(
        name=name,
        chain=chain,
        description=desc,
        url=url,
        deadline=deadline,
    )
    db.add_airdrop(airdrop)

    await update.message.reply_text(
        f"✅ **{name}** added!\n"
        f"Chain: {chain} | Deadline: {deadline or 'TBA'}\n"
        f"Use /analyze {name} for MiMo deep analysis",
        parse_mode="Markdown",
    )


async def cmd_analyze(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Deep MiMo analysis of a specific airdrop."""
    name = update.message.text.replace("/analyze", "").strip()
    if not name:
        await update.message.reply_text("Usage: `/analyze <airdrop_name>`", parse_mode="Markdown")
        return

    airdrop = db.get_airdrop(name)
    if not airdrop:
        await update.message.reply_text(f"❌ Airdrop '{name}' not found. Use /airdrops to see tracked ones.")
        return

    await update.message.reply_text(f"🧠 MiMo analyzing **{name}**...\nLong chain reasoning in progress...", parse_mode="Markdown")

    wallet_ctx = _wallet_summary()
    airdrop_info = f"{airdrop.description}\nURL: {airdrop.url}\nRequirements: {airdrop.requirements}\nDeadline: {airdrop.deadline}"

    result = await mimo_reasoner.analyze_airdrop(
        airdrop_name=name,
        airdrop_info=airdrop_info,
        wallet_data=wallet_ctx,
        chain=airdrop.chain,
    )

    # MiMo response might be long
    if len(result) > 4000:
        # Split into parts
        parts = [result[i:i+4000] for i in range(0, len(result), 4000)]
        for i, part in enumerate(parts):
            await update.message.reply_text(part, parse_mode="Markdown")
    else:
        await update.message.reply_text(result, parse_mode="Markdown")


async def cmd_risk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Risk assessment for URL or contract."""
    target = update.message.text.replace("/risk", "").strip()
    if not target:
        await update.message.reply_text("Usage: `/risk <url_or_contract_address>`", parse_mode="Markdown")
        return

    chain = "ethereum"
    if "arb" in target.lower():
        chain = "arbitrum"
    elif "base" in target.lower():
        chain = "base"

    await update.message.reply_text(f"🛡️ MiMo risk assessment for `{target[:30]}...`...", parse_mode="Markdown")

    result = await mimo_reasoner.risk_assessment(target, chain)
    await update.message.reply_text(result, parse_mode="Markdown")


async def cmd_guide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Generate claim guide for a specific airdrop."""
    name = update.message.text.replace("/guide", "").strip()
    if not name:
        await update.message.reply_text("Usage: `/guide <airdrop_name>`", parse_mode="Markdown")
        return

    airdrop = db.get_airdrop(name)
    if not airdrop:
        await update.message.reply_text(f"❌ Airdrop '{name}' not found.")
        return

    await update.message.reply_text(f"📋 Generating claim guide for **{name}**...", parse_mode="Markdown")

    wallet_ctx = _wallet_summary()
    result = await mimo_reasoner.generate_claim_guide(
        airdrop_name=name,
        wallet_address=config.WALLETS["main"]["address"],
        chain=airdrop.chain,
        requirements=airdrop.requirements,
    )

    await update.message.reply_text(result, parse_mode="Markdown")


async def cmd_alerts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View pending alerts."""
    alerts = db.get_pending_alerts()

    if not alerts:
        await update.message.reply_text("✅ No pending alerts. All clear!")
        return

    lines = ["🔔 **Pending Alerts**\n"]
    for a in alerts:
        type_emoji = {"new": "🆕", "deadline": "⏰", "claim_ready": "💰"}.get(a.alert_type, "📌")
        lines.append(f"{type_emoji} [{a.alert_type}] {a.wallet_label}")
        lines.append(f"  {a.message[:100]}")
        lines.append("")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Free chat about crypto with MiMo."""
    message = update.message.text.replace("/chat", "").strip()
    if not message:
        await update.message.reply_text("Usage: `/chat <your question>`", parse_mode="Markdown")
        return

    wallet_ctx = _wallet_summary()
    result = await mimo_reasoner.quick_chat(message, wallet_ctx)
    await update.message.reply_text(result, parse_mode="Markdown")


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bot status and stats."""
    stats = db.get_stats()
    wallet_count = len(config.WALLETS)
    chain_count = len(config.SCAN_CHAINS)

    lines = [
        "📊 **Bot Status**\n",
        f"🤖 **Wallets:** {wallet_count} loaded",
        f"⛓️ **Chains:** {', '.join(config.SCAN_CHAINS)}",
        f"🎯 **Active Airdrops:** {stats['active_airdrops']}",
        f"🔔 **Pending Alerts:** {stats['pending_alerts']}",
        f"🔍 **Total Scans:** {stats['total_scans']}",
        f"🧠 **MiMo Model:** {config.MIMO_MODEL}",
        f"🌐 **MiMo Endpoint:** {config.MIMO_BASE_URL[:40]}...",
        "",
        "**Wallet Addresses:**",
    ]
    for label, w in config.WALLETS.items():
        lines.append(f"  {w['label']}: `{w['address'][:10]}...{w['address'][-6:]}`")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle non-command text as free chat."""
    text = update.message.text.strip()
    if not text:
        return

    wallet_ctx = _wallet_summary()
    result = await mimo_reasoner.quick_chat(text, wallet_ctx)
    await update.message.reply_text(result, parse_mode="Markdown")


# ═══════════════════════ MAIN ═══════════════════════


async def post_init(app: Application):
    """Set bot commands in Telegram menu."""
    commands = [
        BotCommand("start", "Welcome message"),
        BotCommand("wallets", "List wallets + balances"),
        BotCommand("scan", "Full multi-wallet scan"),
        BotCommand("airdrops", "List tracked airdrops"),
        BotCommand("add", "Add airdrop: /add Name | chain | desc"),
        BotCommand("analyze", "Deep MiMo analysis"),
        BotCommand("risk", "Risk assessment"),
        BotCommand("guide", "Claim guide generator"),
        BotCommand("alerts", "Pending alerts"),
        BotCommand("chat", "Free crypto chat"),
        BotCommand("status", "Bot stats"),
    ]
    await app.bot.set_my_commands(commands)
    logger.info("Bot commands registered")


def main():
    if not config.TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not set! Add it to .env")
        sys.exit(1)

    logger.info(f"Starting Airdrop Intel Bot with {len(config.WALLETS)} wallets")

    app = (
        Application.builder()
        .token(config.TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    # Register handlers
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("wallets", cmd_wallets))
    app.add_handler(CommandHandler("scan", cmd_scan))
    app.add_handler(CommandHandler("airdrops", cmd_airdrops))
    app.add_handler(CommandHandler("add", cmd_add))
    app.add_handler(CommandHandler("analyze", cmd_analyze))
    app.add_handler(CommandHandler("risk", cmd_risk))
    app.add_handler(CommandHandler("guide", cmd_guide))
    app.add_handler(CommandHandler("alerts", cmd_alerts))
    app.add_handler(CommandHandler("chat", cmd_chat))
    app.add_handler(CommandHandler("status", cmd_status))

    # Free text → MiMo chat
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    logger.info("Bot is running! Press Ctrl+C to stop.")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
