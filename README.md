# Pocket Action Demo — starter

This is a **demo signal receiver**, not a finished live Pocket Option bot.

## What it does
- Accepts OHLC candles at `POST /candles`.
- Applies a deliberately conservative educational price-action filter.
- Sends a Telegram message when configured and when a signal passes the filter.
- Has no trade execution and no Pocket Option login/session integration.

## Important limitations
- No OTC market feed is included. The app cannot discover or read Pocket Option OTC prices by itself.
- Connect only a permitted, reliable feed that matches the platform's displayed OTC prices. Do not use browser scraping or unofficial account automation.
- A five-second expiry is extremely sensitive to latency. Test signal timestamps, feed delay and execution delay before evaluating performance.
- No 80% win rate is promised. Measure results on a separate out-of-sample demo period, include ties/expired signals, and publish the sample size.

## Deploy on Render
1. Put this folder in a private GitHub repository.
2. In Render, choose **New > Blueprint**, then connect the repository. Render reads `render.yaml`.
3. In the service Environment settings, add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` as secret values. Never commit them to GitHub or send them in chat.
4. Deploy. Open the service URL; `/` should return a JSON health response.
5. Send a test POST request to `/candles` using 20 or more OHLC candles from a permitted demo data source.

## API example
`POST https://YOUR-SERVICE.onrender.com/candles`

JSON body:
```json
{
  "asset": "EUR/USD OTC",
  "candles": [
    {"open": 1.0, "high": 1.02, "low": 0.99, "close": 1.01}
  ]
}
```
The example above has only one candle; send at least 20 for the endpoint to analyze it.

## Telegram setup
Create a bot using Telegram's official BotFather, start a private chat with it, then obtain your chat ID using a trusted Telegram method. Store both values only in Render environment variables.

## Strategy note
The current signal rules are a minimal scaffold (engulfing, pin-bar and close beyond the previous 20-candle range). With `MIN_SCORE=3`, all three checks must agree, so signals will be rare. This is not a validated five-second strategy and does not establish profitability.
