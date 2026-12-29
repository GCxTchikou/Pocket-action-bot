import os
import time
import logging
from typing import List, Literal, Optional
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("pocket-action-demo")

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
MIN_SCORE = int(os.getenv("MIN_SCORE", "3"))
SIGNAL_COOLDOWN = int(os.getenv("SIGNAL_COOLDOWN_SECONDS", "60"))
last_sent = {}

app = FastAPI(title="Pocket Action Demo", version="0.1.0")

class Candle(BaseModel):
    open: float
    high: float
    low: float
    close: float
    timestamp: Optional[int] = None

class CandleBatch(BaseModel):
    asset: str = Field(..., min_length=2, max_length=40)
    candles: List[Candle] = Field(..., min_length=20, max_length=500)

def analyze(candles: List[Candle]):
    """Conservative educational price-action filter; requires recent OHLC candles."""
    c = candles[-1]
    prev = candles[-2]
    recent = candles[-21:-1]
    body = abs(c.close - c.open)
    rng = max(c.high - c.low, 1e-12)
    upper_wick = c.high - max(c.open, c.close)
    lower_wick = min(c.open, c.close) - c.low

    resistance = max(x.high for x in recent)
    support = min(x.low for x in recent)

    bullish_engulf = (
        c.close > c.open and prev.close < prev.open and
        c.open <= prev.close and c.close >= prev.open
    )
    bearish_engulf = (
        c.close < c.open and prev.close > prev.open and
        c.open >= prev.close and c.close <= prev.open
    )
    bullish_pin = lower_wick > body * 2 and upper_wick < max(body, 1e-12) and c.close > c.open
    bearish_pin = upper_wick > body * 2 and lower_wick < max(body, 1e-12) and c.close < c.open

    # Avoid calling a breakout from a single tick: use candle close beyond prior range.
    bullish_break = c.close > resistance
    bearish_break = c.close < support

    call_score = sum([bullish_engulf, bullish_pin, bullish_break])
    put_score = sum([bearish_engulf, bearish_pin, bearish_break])

    if call_score >= MIN_SCORE:
        return "CALL", call_score, "توافق نمط شمعة صاعد مع كسر/تأكيد سعري"
    if put_score >= MIN_SCORE:
        return "PUT", put_score, "توافق نمط شمعة هابط مع كسر/تأكيد سعري"
    return "WAIT", max(call_score, put_score), "الشروط غير مكتملة"

async def send_telegram(message: str):
    if not BOT_TOKEN or not CHAT_ID:
        log.warning("Telegram not configured; signal not sent.")
        return False
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(url, json={"chat_id": CHAT_ID, "text": message})
        response.raise_for_status()
    return True

@app.get("/")
def health():
    return {"status": "running", "mode": "demo", "live_market_feed": False}

@app.post("/candles")
async def receive_candles(batch: CandleBatch):
    if len(batch.candles) < 20:
        raise HTTPException(400, "At least 20 candles are required.")
    direction, score, reason = analyze(batch.candles)
    now = time.time()
    sent = False
    if direction != "WAIT":
        key = batch.asset.upper()
        if now - last_sent.get(key, 0) >= SIGNAL_COOLDOWN:
            message = (
                f"🧪 DEMO PRICE ACTION SIGNAL\\n"
                f"Asset: {batch.asset}\\n"
                f"Signal: {direction}\\n"
                f"Expiry requested: 5 seconds\\n"
                f"Filter score: {score}/3\\n"
                f"Reason: {reason}\\n"
                f"Note: test signal only; not a verified trade recommendation."
            )
            sent = await send_telegram(message)
            last_sent[key] = now
    return {"asset": batch.asset, "signal": direction, "score": score,
            "reason": reason, "telegram_sent": sent, "mode": "demo"}
@app.get("/test-telegram")
async def test_telegram():
    try:
        sent = await send_telegram(
            "✅ مبروك! Telegram مربوط بنجاح مع Pocket Action Bot."
        )
        return {"telegram_sent": sent}
    except Exception as e:
        return {"telegram_sent": False, "error": str(e)}
@app.get("/test-otcharts")
async def test_otcharts():
    key = os.getenv("OTCHARTS_API_KEY", "")

    if not key:
        return {"ok": False, "error": "API key missing"}

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                "https://otcharts.com/v1/symbols",
                params={"venue": "otc"},
                headers={"Authorization": f"Bearer {key}"}
            )

        if response.status_code != 200:
            return {
                "ok": False,
                "status": response.status_code,
                "detail": response.text[:300]
            }

        data = response.json()
        return {
            "ok": True,
            "venue": data.get("venue"),
            "count": data.get("count"),
            "symbols": data.get("symbols", [])
        }

    except httpx.HTTPError:
        return {"ok": False, "error": "Connection failed"}
