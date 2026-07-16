"""
video_gen.py — Video generation via OpenRouter (wan2.6) for the AI Content Engine.

Takes the hero image (from FLux 1.0) and generates a short promotional
video clip (~5 seconds) using the wan2.6 video model with the dedicated
MEDIA_API_KEY (separate from the text key).

Key architecture
----------------
MEDIA_API_KEY  →  dedicated OpenRouter key for video (separate from text key)
No more Runway dependency — everything goes through OpenRouter.

Functions
---------
build_motion_prompt(product, tone) → str — descriptive motion prompt
generate_video(image_url, product, tone) → str — URL of the generated video
"""

import json
import time
import httpx
from config import MEDIA_API_KEY, VIDEO_MODEL


# ═══════════════════════════════════════════════════════════
#  PROMPT 5 — Promotional Video (motion prompt)
# ═══════════════════════════════════════════════════════════

# Tone-specific motion guidance
TONE_MOTION_MAP = {
    "playful": "lively bounce, bright energetic pulse",
    "premium": "slow elegant drift, subtle light glint",
    "eco": "gentle sway, soft natural light shift",
    "professional": "smooth steady push-in, clean linear motion",
}


def build_motion_prompt(product: str, tone: str = "professional") -> str:
    """
    Build a descriptive motion prompt for video generation.

    Keeps duration at 5 seconds. Describes camera movement,
    lighting changes, and overall feel — all in service of the product.
    """
    motion_style = TONE_MOTION_MAP.get(tone, TONE_MOTION_MAP["professional"])

    prompt = (
        f"Product showcase for {product}. "
        f"{motion_style}. "
        f"Camera slowly pushes in, revealing more detail. "
        f"Background remains mostly still and out of focus. "
        f"Soft ambient light shifts gently across the scene. "
        f"Duration: 5 seconds. "
        f"Smooth, cinematic, professional."
    )
    return prompt


# ── OpenRouter client (using MEDIA_API_KEY) ────────────────

OPENROUTER_BASE = "https://openrouter.ai/api/v1"

def generate_video(image_url: str, product: str,
                   tone: str = "professional") -> str:
    """
    Generate a promotional video via OpenRouter using the wan2.6 model and dedicated MEDIA_API_KEY.

    Uses OpenRouter's chat completions endpoint with the wan2.6 video model.
    The hero image URL and motion prompt are passed in the request.

    Falls back to a placeholder on failure.

    Returns
    -------
    str — URL of the generated video or a placeholder.
    """
    motion_prompt = build_motion_prompt(product, tone)

    # ── Call OpenRouter's video model ──────────────────────
    try:
        # Step 1: Submit generation request (uses chat completions endpoint)
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(
                f"{OPENROUTER_BASE}/chat/completions",
                headers={
                    "Authorization": f"Bearer {MEDIA_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": VIDEO_MODEL,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image_url",
                                    "image_url": {"url": image_url},
                                },
                                {
                                    "type": "text",
                                    "text": motion_prompt,
                                },
                            ],
                        }
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()

        # ── Extract video URL from response ────────────────
        # Response varies by model/provider — try many patterns

        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")

        # 1. Some models embed JSON with video details in content
        try:
            parsed = json.loads(content)
            video_url = (parsed.get("video_url") or parsed.get("url")
                         or parsed.get("output", {}).get("video_url", "")
                         or parsed.get("data", [{}])[0].get("url", ""))
            if video_url:
                return video_url

            # Some models return a generation ID (async) — poll for result
            gen_id = (parsed.get("id") or parsed.get("generation_id")
                      or data.get("id") or data.get("generation_id"))
            if gen_id:
                return _poll_video_result(gen_id)
        except (json.JSONDecodeError, TypeError):
            pass

        # 2. Plain URL in content
        if content and content.startswith("http"):
            return content.strip()

        # 3. Top-level response fields
        fallback_url = (data.get("url") or data.get("video_url")
                        or data.get("output", {}).get("video_url", "")
                        or data.get("data", [{}])[0].get("url", ""))
        if fallback_url:
            return fallback_url

        # 4. Check for async generation ID at top level
        gen_id = data.get("id") or data.get("generation_id")
        if gen_id:
            return _poll_video_result(gen_id)

        return "https://placehold.co/640x360/1a1a2e/eee?text=Check+OpenRouter+Response"

    except Exception as e:
        return f"https://placehold.co/640x360/1a1a2e/eee?text=Video+Error"


def _poll_video_result(gen_id: str, max_polls: int = 30, poll_interval: int = 5) -> str:
    """Poll OpenRouter for an async video generation result.

    Some video models return a generation ID immediately and complete
    asynchronously. This helper polls the status endpoint up to max_polls
    times with a gap of poll_interval seconds between attempts.
    """
    try:
        with httpx.Client(timeout=30.0) as client:
            for _ in range(max_polls):
                time.sleep(poll_interval)
                resp = client.get(
                    f"{OPENROUTER_BASE}/generations?id={gen_id}",
                    headers={
                        "Authorization": f"Bearer {MEDIA_API_KEY}",
                    },
                )
                if resp.status_code != 200:
                    continue
                data = resp.json()
                status = data.get("status", "")
                if status == "completed":
                    video_url = (data.get("url") or data.get("video_url")
                                 or data.get("output", {}).get("video_url", "")
                                 or data.get("data", [{}])[0].get("url", ""))
                    if video_url:
                        return video_url
                    break
                elif status in ("failed", "error"):
                    break
            return "https://placehold.co/640x360/1a1a2e/eee?text=Video+Timeout"
    except Exception:
        return "https://placehold.co/640x360/1a1a2e/eee?text=Video+Poll+Error"
