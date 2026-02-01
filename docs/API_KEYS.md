# API Keys Setup Guide

HAWK uses external APIs for weather and news features. This guide shows you how to get and configure your API keys.

## Required API Keys

| Feature | API | Environment Variable |
|---------|-----|---------------------|
| Weather | OpenWeatherMap | `OPENWEATHER_API_KEY` |
| News | GNews | `GNEWS_API_KEY` |

---

## Getting Your API Keys

### 1. OpenWeatherMap (Weather & Forecast)

1. Go to [https://openweathermap.org/api](https://openweathermap.org/api)
2. Click "Sign Up" and create a free account
3. After email verification, go to your [API Keys page](https://home.openweathermap.org/api_keys)
4. Copy your default key or generate a new one

**Free tier includes:**
- 1,000 API calls/day
- Current weather data
- 5-day forecast

### 2. GNews (Headlines)

1. Go to [https://gnews.io/](https://gnews.io/)
2. Click "Get API Key" or "Register"
3. Create a free account
4. Copy your API key from the dashboard

**Free tier includes:**
- 100 requests/day
- Headlines from 60,000+ sources
- Good international coverage (including France!)
- Search articles

---

## Setting Up Environment Variables (Windows)

### Option A: Permanent Setup (Recommended)

This makes the keys available in all future terminal sessions.

**Using System Properties:**

1. Press `Win + R`, type `sysdm.cpl`, press Enter
2. Go to **Advanced** tab → **Environment Variables**
3. Under "User variables", click **New**
4. Add each key:
   - Variable name: `OPENWEATHER_API_KEY`
   - Variable value: `your_api_key_here`
5. Repeat for `GNEWS_API_KEY`
6. Click OK, then restart your terminal

**Using PowerShell (Admin):**

```powershell
[System.Environment]::SetEnvironmentVariable("OPENWEATHER_API_KEY", "your_key_here", "User")
[System.Environment]::SetEnvironmentVariable("GNEWS_API_KEY", "your_key_here", "User")
```

Then restart your terminal for changes to take effect.

### Option B: Session-Only Setup

These keys will only work in the current terminal session.

**PowerShell:**

```powershell
$env:OPENWEATHER_API_KEY = "your_key_here"
$env:GNEWS_API_KEY = "your_key_here"
```

**Command Prompt:**

```cmd
set OPENWEATHER_API_KEY=your_key_here
set GNEWS_API_KEY=your_key_here
```

---

## Verifying Your Setup

After setting up your keys, test them with HAWK:

```powershell
python main.py -c "what's the weather in Paris"
python main.py -c "show me today's news"
```

If you see weather data or news headlines, your keys are configured correctly!

---

## Troubleshooting

### "GNEWS_API_KEY not set"

- Make sure you restarted your terminal after setting the variable
- Verify the key: `echo $env:GNEWS_API_KEY` (PowerShell)
- Check for typos in the variable name

### "API key invalid" or "401 Unauthorized"

- New OpenWeatherMap keys take ~10 minutes to activate
- Verify you copied the full key without extra spaces
- Check your API dashboard for key status

### "Rate limit exceeded"

- Free tiers have daily limits
- Wait 24 hours or upgrade your plan

---

## Security Notes

- **Never commit API keys to Git** - They're in environment variables for a reason
- **Don't share your keys** - Anyone with your key uses your quota
- **Regenerate if exposed** - If you accidentally share a key, generate a new one

