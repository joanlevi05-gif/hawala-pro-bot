from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import pytz

# ================= CONFIG =================
TOKEN = "8123145502:AAEExvK2AZYMnU2jVuxQAwcRGZCbxHBGseE" 
IST = pytz.timezone("Asia/Kolkata")
# =========================================

# ---------- TIME ----------
def ist_now():
    return datetime.now(IST).strftime("%d %b %Y | %I:%M %p IST")

def entry_expiry(minutes):
    entry = datetime.now(IST) + timedelta(seconds=10)
    expiry = entry + timedelta(minutes=minutes)
    return entry.strftime("%I:%M:%S %p"), expiry.strftime("%I:%M:%S %p")

# ---------- INDICATORS ----------
def RSI(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def EMA(series, period):
    return series.ewm(span=period, adjust=False).mean()

def supertrend(close, period=10):
    ema = EMA(close, period)
    return "GREEN" if close.iloc[-1] > ema.iloc[-1] else "RED"

# ---------- AI ENGINE ----------
def ai_analysis(symbol):
    data = yf.download(symbol, interval="1m", period="1d", progress=False)

    if data.empty or len(data) < 60:
        return None

    close = data["Close"]
    rsi = RSI(close).iloc[-1]
    ema50 = EMA(close, 50).iloc[-1]
    ema200 = EMA(close, 200).iloc[-1]
    st = supertrend(close)

    confidence = 0
    trend = "SIDEWAYS"

    if ema50 > ema200:
        trend = "UPTREND"
        confidence += 25
    elif ema50 < ema200:
        trend = "DOWNTREND"
        confidence += 25

    if 45 <= rsi <= 60:
        confidence += 25

    if st == "GREEN" and trend == "UPTREND":
        confidence += 25
    if st == "RED" and trend == "DOWNTREND":
        confidence += 25

    if confidence >= 75:
        decision = "BUY" if trend == "UPTREND" else "SELL"
    else:
        decision = "NO TRADE"

    return {
        "decision": decision,
        "trend": trend,
        "rsi": round(rsi, 2),
        "ema50": round(ema50, 2),
        "ema200": round(ema200, 2),
        "supertrend": st,
        "confidence": confidence
    }

# ---------- UI MENUS ----------
def category_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💱 Currencies", callback_data="cat_fx")],
        [InlineKeyboardButton("❌ OTC (Blocked)", callback_data="cat_otc")]
    ])

def asset_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("EUR / USD", callback_data="asset_EURUSD=X")],
        [InlineKeyboardButton("GBP / USD", callback_data="asset_GBPUSD=X")],
        [InlineKeyboardButton("USD / JPY", callback_data="asset_USDJPY=X")],
        [InlineKeyboardButton("⬅ Back", callback_data="back_cat")]
    ])

def timeframe_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⏱ 5 Min", callback_data="tf_5")],
        [InlineKeyboardButton("⏱ 15 Min", callback_data="tf_15")],
        [InlineKeyboardButton("⬅ Back", callback_data="back_asset")]
    ])

# ---------- HANDLERS ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 TRADEMIND STYLE – AI SIGNAL BOT\n\n"
        "📌 Indicators: RSI + EMA + Supertrend\n"
        "📌 Market: LIVE only\n"
        "📌 Mode: Step-by-step analysis\n\n"
        "👇 Start below",
        parse_mode="Markdown",
        reply_markup=category_menu()
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    # CATEGORY
    if q.data == "cat_fx":
        await q.edit_message_text(
            "💱 Select Asset",
            reply_markup=asset_menu()
        )
        return

    if q.data == "cat_otc":
        await q.edit_message_text("❌ OTC Market not supported")
        return

    # ASSET
    if q.data.startswith("asset_"):
        context.user_data["symbol"] = q.data.replace("asset_", "")
        await q.edit_message_text(
            "⏱ Select Timeframe",
            reply_markup=timeframe_menu()
        )
        return

    # TIMEFRAME
    if q.data.startswith("tf_"):
        minutes = int(q.data.split("_")[1])
        symbol = context.user_data.get("symbol")

        await q.edit_message_text("🔍 AI analyzing market…")

        result = ai_analysis(symbol)
        if not result:
            await q.edit_message_text("⚠️ No clear signal now")
            return

        entry, expiry = entry_expiry(minutes)

        msg = (
            "📊 MARKET ANALYSIS\n\n"
            f"Step 1️⃣ Trend:\n→ {result['trend']}\n\n"
            f"Step 2️⃣ RSI:\n→ {result['rsi']}\n\n"
            f"Step 3️⃣ EMA:\n→ EMA50: {result['ema50']} | EMA200: {result['ema200']}\n\n"
            f"Step 4️⃣ Supertrend:\n→ {result['supertrend']}\n\n"
            f"Step 5️⃣ AI Decision:\n→ {result['decision']}\n\n"
            "━━━━━━━━━━━━━━\n"
            f"🎯 Confidence: {result['confidence']}%\n"
            f"🕒 Entry: {entry}\n"
            f"⌛ Expiry: {expiry}\n"
            f"🇮🇳 {ist_now()}\n\n"
            "⚠️ Educational purpose only\n"
            "⚠️ Manual decision required"
        )

        await q.edit_message_text(msg, parse_mode="Markdown")
        return

    # BACK BUTTONS
    if q.data == "back_cat":
        await q.edit_message_text("Select Market", reply_markup=category_menu())

    if q.data == "back_asset":
        await q.edit_message_text("Select Asset", reply_markup=asset_menu())

# ---------- RUN ----------
if _name_ == "_main_":
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))

    print("✅ TradeMind-style AI Bot Running")
    app.run_polling()
