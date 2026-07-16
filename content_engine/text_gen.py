"""
text_gen.py — Three text-generation prompts for the AI Content Engine.

Functions
---------
generate_tagline(product, audience, tone)      → Few-shot → short tagline string
generate_blog_intro(product, audience, tone, tagline) → Role-based → ~200 word intro
generate_social_posts(product, audience, tone)  → Structured-output → dict with per-platform variants

All three call OpenRouter via a shared helper.
"""

import json
from typing import Optional
from openai import OpenAI
from config import OPENROUTER_API_KEY, TEXT_MODEL

# ── Shared OpenRouter client ───────────────────────────────
_client: Optional[OpenAI] = None

def _get_client() -> OpenAI:
    """Return a cached OpenRouter client."""
    global _client
    if _client is None:
        _client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY,
        )
    return _client


def _call_openrouter(system: str, user: str, max_tokens: int = 500,
                     temperature: float = 0.7) -> str:
    """
    Shared helper: call OpenRouter chat completion and return text.
    Simple retry: one retry on failure.
    """
    client = _get_client()
    for attempt in range(2):
        try:
            resp = client.chat.completions.create(
                model=TEXT_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            if attempt == 1:
                return f"[Error generating text: {e}]"
    return "[Error: max retries exceeded]"


# ═══════════════════════════════════════════════════════════
#  PROMPT 1 — Campaign Tagline (few-shot)
# ═══════════════════════════════════════════════════════════

# Few-shot examples keyed by brand tone.
FEW_SHOT_EXAMPLES = {
    "playful": [
        ("BubbleBot", "Kids aged 6–12", "playful",
         "Where every bubble tells a story"),
        ("Zing! Energy Drink", "Teens and young adults", "playful",
         "Unleash the fizz, own the moment"),
        ("Wobble Toys", "Toddlers and parents", "playful",
         "Wobble, giggle, grow — one toy at a time"),
    ],
    "premium": [
        ("Aurora Timepieces", "Affluent professionals aged 35–55", "premium",
         "Time, refined"),
        ("Velvet Escape", "Luxury travellers", "premium",
         "Escape the ordinary, embrace the extraordinary"),
        ("Opus Cognac", "Connoisseurs aged 40+", "premium",
         "A legacy in every sip"),
    ],
    "eco": [
        ("GreenLeaf Tableware", "Eco-conscious families", "eco",
         "Nourish your table, nurture the planet"),
        ("ReRoot Coffee", "Sustainability-minded millennials", "eco",
         "Brewed for the planet, roasted for you"),
        ("PureTide", "Ocean advocates and surfers", "eco",
         "Clean waves, clean conscience"),
    ],
    "professional": [
        ("DataSphere Analytics", "Enterprise data teams", "professional",
         "Turn data into decisions"),
        ("CloudSync Pro", "IT managers", "professional",
         "Sync smarter, work faster"),
        ("SafeHaven Cyber", "Security-conscious enterprises", "professional",
         "Trust built on zero compromise"),
    ],
}


def generate_tagline(product: str, audience: str, tone: str = "professional") -> str:
    """
    Few-shot prompt: returns ONE campaign tagline (max 10 words, no hashtags).
    The brand tone controls which few-shot examples are injected.
    """
    examples = FEW_SHOT_EXAMPLES.get(tone, FEW_SHOT_EXAMPLES["professional"])
    example_block = "\n\n".join(
        f"Product: {p}\nAudience: {a}\nTone: {t}\nTagline: \"{tag}\""
        for p, a, t, tag in examples
    )
    system = (
        "You are a world-class creative director. "
        "You distill products into one unforgettable line. "
        "Your taglines are punchy, evocative, and never generic."
    )
    user = (
        f"Study these examples carefully:\n\n"
        f"{example_block}\n\n"
        f"Now generate ONE campaign tagline for:\n"
        f"Product: {product}\n"
        f"Audience: {audience}\n"
        f"Tone: {tone}\n\n"
        f"Rules:\n"
        f"- Max 10 words\n"
        f"- No hashtags\n"
        f"- Match the '{tone}' tone exactly\n"
        f"- Output ONLY the tagline text"
    )
    return _call_openrouter(system, user, max_tokens=60, temperature=0.8)


# ═══════════════════════════════════════════════════════════
#  PROMPT 2 — Blog Introduction (role-based)
# ═══════════════════════════════════════════════════════════

def generate_blog_intro(product: str, audience: str, tone: str,
                         tagline: str) -> str:
    """
    Role-based prompt: content strategist persona.
    Weaves the campaign tagline into a ~200-word blog introduction.
    """
    system = (
        f"You are a senior content strategist who writes for {audience}. "
        f"Your openings hook the reader immediately. "
        f"Every sentence earns its place."
    )
    user = (
        f"Write a ~200-word blog introduction for {product}.\n\n"
        f"Weave in this tagline naturally: \"{tagline}\"\n\n"
        f"Tone: {tone}\nAudience: {audience}\n\n"
        f"Structure: Hook → Problem → Solution (with tagline) → Tease.\n"
        f"Output only the blog intro text."
    )
    return _call_openrouter(system, user, max_tokens=500, temperature=0.7)


# ═══════════════════════════════════════════════════════════
#  PROMPT 3 — Social Media Posts (structured output)
# ═══════════════════════════════════════════════════════════

def generate_social_posts(product: str, audience: str, tone: str) -> dict:
    """
    Structured-output prompt: returns a dict with per-platform social posts.
    Keys: twitter (≤280), instagram (≤2200), linkedin (≤700).
    """
    system = (
        "You are a social media copywriter who tailors every post to the platform. "
        "You respect character limits. You never use markdown fences."
    )
    user = (
        f"Generate social posts for {product}.\n"
        f"Audience: {audience}\nTone: {tone}\n\n"
        f"Return ONLY valid JSON (no fences):\n"
        f"{{\"twitter\": string (max 280 chars), "
        f"\"instagram\": string (max 2200 chars), "
        f"\"linkedin\": string (max 700 chars)}}"
    )
    raw = _call_openrouter(system, user, max_tokens=800, temperature=0.7)
    try:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            first_newline = cleaned.find("\n")
            if first_newline != -1:
                cleaned = cleaned[first_newline:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3].strip()
        return json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        return {
            "twitter": raw[:280],
            "instagram": raw[:2200],
            "linkedin": raw[:700],
        }