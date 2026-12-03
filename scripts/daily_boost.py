"""Morning Boost : génère le message du jour avec Gemini ou Groq et l'envoie en notification.

Lancé chaque matin par GitHub Actions (.github/workflows/daily-boost.yml).
Variables d'environnement (secrets GitHub) :
  GEMINI_API_KEY      clé API Google Gemini (aistudio.google.com)  ┐ une des deux
  GROQ_API_KEY        clé API Groq (console.groq.com)              ┘ suffit
  VAPID_PRIVATE_KEY   clé privée VAPID (pour les notifs)
  PUSH_SUBSCRIPTIONS  abonnement(s) copié(s) depuis l'app (objet JSON ou liste)
  USER_NAME           ton prénom (défaut : Obine)
  USER_PROFILE        quelques mots sur toi pour personnaliser (optionnel)
  ENGLISH_LEVEL       A2, B1, B2, C1... (défaut : B1)
  FORCE               "true" pour envoyer même hors créneau / même si déjà envoyé
"""
import datetime as dt
import json
import os
import pathlib
import sys
from zoneinfo import ZoneInfo

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
MSG_DIR = ROOT / "docs" / "messages"
TZ = ZoneInfo("Europe/Paris")

NAME = os.environ.get("USER_NAME") or "Obine"
PROFILE = os.environ.get("USER_PROFILE") or (
    "24 years old, master's student in cybersecurity, apprentice in a cybersecurity "
    "company, loves CTFs and pentesting, originally from Benin, lives in northern France."
)
LEVEL = os.environ.get("ENGLISH_LEVEL") or "B1"
FORCE = (os.environ.get("FORCE") or "").lower() in ("1", "true", "yes")
GEMINI_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-flash-latest",
                 "gemini-3-flash-preview", "gemini-2.5-flash"]
GROQ_MODELS = ["llama-3.3-70b-versatile", "openai/gpt-oss-120b", "llama-3.1-8b-instant"]


def provider():
    """Gemini if its key is set, otherwise Groq. Returns (url, key, models)."""
    custom = os.environ.get("AI_MODEL") or os.environ.get("GROQ_MODEL")
    if os.environ.get("GEMINI_API_KEY"):
        return ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                os.environ["GEMINI_API_KEY"], [m for m in [custom] + GEMINI_MODELS if m])
    if os.environ.get("GROQ_API_KEY"):
        return ("https://api.groq.com/openai/v1/chat/completions",
                os.environ["GROQ_API_KEY"], [m for m in [custom] + GROQ_MODELS if m])
    sys.exit("❌ Ajoute le secret GEMINI_API_KEY (ou GROQ_API_KEY) dans GitHub.")


def parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text[text.find("{"): text.rfind("}") + 1])


THEMES = {
    0: "Monday: fresh start energy, new week, you've got this.",
    1: "Tuesday: tech & cybersecurity English (words she'll use at work).",
    2: "Wednesday: humour day, make her laugh out loud.",
    3: "Thursday: professional English (meetings, emails, speaking up with confidence).",
    4: "Friday: celebrate the week's wins, pride, self-worth.",
    5: "Saturday: chill, phrasal verbs and everyday slang.",
    6: "Sunday: rest, self-love, gratitude, gentle reflection.",
}

SCHEMA_HINT = """Return ONLY a JSON object with exactly these keys:
{
  "headline": "short catchy notification title, max 45 chars, with 1 emoji",
  "teaser": "one-line notification body, max 90 chars, makes her want to open the app",
  "message": "the main encouragement, 3-5 sentences, warm, personal, confident, in English",
  "message_fr": "French translation of message",
  "joke": "a short clean joke or funny line in English (cyber/tech/daily-life humour)",
  "joke_fr": "French translation of the joke",
  "affirmation": "one powerful 'I am...' or 'I can...' sentence to say out loud",
  "word": {"term": "", "type": "noun/verb/adj...", "meaning": "simple English definition",
           "fr": "French translation", "example": "example sentence using it"},
  "expression": {"phrase": "an idiom or phrasal verb", "meaning": "simple English explanation",
                 "fr": "French equivalent", "example": "example sentence"},
  "pronunciation_tip": "one quick tip on a sound French speakers find hard, with 2 example words",
  "challenge": "a tiny English challenge for today (say/write/think something in English, 1-2 min)"
}"""


def already_used() -> list[str]:
    """Words/expressions from the last 30 days, so the AI doesn't repeat itself."""
    used = []
    for f in sorted(MSG_DIR.glob("20*.json"))[-30:]:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            used += [d.get("word", {}).get("term", ""), d.get("expression", {}).get("phrase", "")]
        except Exception:
            pass
    return [u for u in used if u]


def generate(today: dt.date) -> dict:
    url, key, models = provider()
    theme = THEMES[today.weekday()]
    system = (
        f"You are {NAME}'s personal morning hype-coach and English teacher. "
        f"About her: {PROFILE} Her English level is {LEVEL}: use vocabulary slightly above it "
        "so she progresses, but keep sentences clear. Tone: warm, funny, genuine, never cheesy "
        "or generic. Speak directly to her with 'you'. Build real self-confidence: remind her "
        "of her strength, her progress, her right to take up space. No em dashes."
    )
    user = (
        f"Today is {today.strftime('%A %d %B %Y')}. Theme of the day: {theme}\n"
        f"Do NOT reuse these words/expressions: {', '.join(already_used()) or 'none yet'}.\n\n"
        + SCHEMA_HINT
    )
    last_err = None
    for model in models:
        try:
            r = requests.post(
                url,
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "model": model,
                    "temperature": 0.95,
                    "response_format": {"type": "json_object"},
                    "messages": [{"role": "system", "content": system},
                                 {"role": "user", "content": user}],
                },
                timeout=60,
            )
            r.raise_for_status()
            data = parse_json(r.json()["choices"][0]["message"]["content"])
            if not data.get("message"):
                raise ValueError("empty answer")
            data["model"] = model
            return data
        except Exception as e:  # try next model
            last_err = e
            print(f"⚠️  {model} failed: {e}", file=sys.stderr)
    raise RuntimeError(f"All AI models failed: {last_err}")


def save(today: dt.date, data: dict) -> None:
    data["date"] = today.isoformat()
    MSG_DIR.mkdir(parents=True, exist_ok=True)
    txt = json.dumps(data, ensure_ascii=False, indent=2)
    (MSG_DIR / f"{today.isoformat()}.json").write_text(txt, encoding="utf-8")
    (MSG_DIR / "latest.json").write_text(txt, encoding="utf-8")
    days = sorted(p.stem for p in MSG_DIR.glob("20*.json"))[-60:]
    (MSG_DIR / "index.json").write_text(json.dumps(days[::-1]), encoding="utf-8")


def push(data: dict) -> None:
    priv = os.environ.get("VAPID_PRIVATE_KEY")
    subs_raw = os.environ.get("PUSH_SUBSCRIPTIONS")
    if not priv or not subs_raw:
        print("ℹ️  No VAPID key or subscription: skipping notification.")
        return
    from pywebpush import WebPushException, webpush

    subs = json.loads(subs_raw)
    subs = subs if isinstance(subs, list) else [subs]
    payload = json.dumps({"title": data.get("headline") or f"Good morning {NAME} ☀️",
                          "body": data.get("teaser") or "Your daily boost is ready!",
                          "url": "./"})
    for s in subs:
        try:
            webpush(subscription_info=s, data=payload, vapid_private_key=priv,
                    vapid_claims={"sub": os.environ.get("VAPID_SUBJECT") or "mailto:morning-boost@example.com"},
                    ttl=6 * 3600)
            print("📲 Notification sent")
        except WebPushException as e:
            print(f"❌ Push failed: {e}", file=sys.stderr)


def main() -> None:
    now = dt.datetime.now(TZ)
    today = now.date()
    if not FORCE:
        # Two crons cover winter/summer time; only the one landing near 7h Paris sends.
        if not (dt.time(6, 45) <= now.time() <= dt.time(10, 0)):
            print(f"⏭️  {now:%H:%M} Paris: not boost time, skipping.")
            return
        if (MSG_DIR / f"{today.isoformat()}.json").exists():
            print("⏭️  Already sent today.")
            return
    data = generate(today)
    save(today, data)
    push(data)
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
