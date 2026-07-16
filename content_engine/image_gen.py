"""
image_gen.py — FLux 1.0 image generation for the AI Content Engine.

Builds a prompt using the Session 3 formula (subject + style + composition + constraints)
and calls the FLux 1.0 model via OpenRouter's chat completions endpoint
using the dedicated MEDIA_API_KEY.

Key architecture
----------------
MEDIA_API_KEY  →  dedicated OpenRouter key for images (separate from text key)

Prompt formula
--------------
build_image_prompt(product, tagline, tone)
  → style derived from tone (playful → bright flat illustration, premium → photorealistic, etc.)
  → compositional direction (centred, shallow DOF, 16:9)
  → constraints (no text, no logos)

Returns
-------
generate_image(product, tagline, tone) → URL string of the generated image
"""

import json
import httpx
from config import MEDIA_API_KEY, IMAGE_MODEL

OPENROUTER_BASE = "https://openrouter.ai/api/v1"


# ── Tone-to-style mapping ──────────────────────────────────
TONE_STYLE_MAP = {
    "playful": "bright flat illustration with vibrant colours and playful shapes",
    "premium": "photorealistic, studio lighting, shallow depth of field, luxurious textures",
    "eco": "watercolour painting, natural earth tones, soft organic textures",
    "professional": "clean modern minimal design, crisp lines, corporate aesthetic",
}


# ═══════════════════════════════════════════════════════════
#  PROMPT 4 — Hero Image (image prompt formula)
# ═══════════════════════════════════════════════════════════

def build_image_prompt(product: str, tagline: str, tone: str = "professional") -> str:
    """
    Construct the image generation prompt programmatically.

    Formula:
      subject + style (from tone) + composition + constraints

    The tagline inspires the visual mood but does not appear as text in the image.
    """
    style = TONE_STYLE_MAP.get(tone, TONE_STYLE_MAP["professional"])

    prompt = (
        f"A {style} showcasing {product}. "
        f"The scene evokes the feeling: \"{tagline}\". "
        f"Centred composition, shallow depth of field, 16:9 aspect ratio. "
        f"No text, no logos, no watermarks. "
        f"Clean background, professional lighting."
    )
    return prompt


def generate_image(product: str, tagline: str, tone: str = "professional") -> str:
    """
    Generate a campaign hero image via FLux 1.0.

    Steps:
      1. Build the image prompt via build_image_prompt()
      2. Call the FLux 1.0 model via OpenRouter's chat completions endpoint
      3. Return the image URL (or a fallback placeholder URL on failure)

    Returns
    -------
    str — URL of the generated image or a placeholder.
    """
    prompt = build_image_prompt(product, tagline, tone)

    # FLux 1.0 on OpenRouter uses the chat completions endpoint,
    # NOT the images.generate() method (which is for DALL-E only).
    try:
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(
                f"{OPENROUTER_BASE}/chat/completions",
                headers={
                    "Authorization": f"Bearer {MEDIA_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": IMAGE_MODEL,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()

            # ── Extract image URL from response ─────────────────
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")

            # Some models wrap the URL in JSON
            try:
                parsed = json.loads(content)
                image_url = (parsed.get("url") or parsed.get("image_url")
                             or parsed.get("data", [{}])[0].get("url", ""))
                if image_url:
                    return image_url
            except (json.JSONDecodeError, TypeError):
                pass

            # Some models return a plain URL
            if content and content.startswith("http"):
                return content.strip()

            # Check top-level response fields
            fallback = (data.get("url") or data.get("image_url")
                        or data.get("output", {}).get("url", "")
                        or data.get("data", [{}])[0].get("url", ""))
            if fallback:
                return fallback

            return f"https://placehold.co/1024x1024/1a1a2e/eee?text={product.replace(' ', '+')}"

    except Exception as e:
        return f"https://placehold.co/1024x1024/1a1a2e/eee?text=Image+Error"
