"""
config.py — API keys + model settings for AI Content Engine.

Loads environment variables from .env and exports constants
used across all modules.

Key architecture
----------------
OPENROUTER_API_KEY  →  text generation only (tagline, blog, social)
MEDIA_API_KEY       →  image + video generation (dedicated OpenRouter key)
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# ── API Keys ───────────────────────────────────────────────
# Key for TEXT generation (OpenRouter)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")

# Key for MEDIA generation — images & videos (OpenRouter)
# Dedicated key so you can keep text and media quotas separate
MEDIA_API_KEY = os.getenv("MEDIA_API_KEY", "")

# ── Model Settings ─────────────────────────────────────────
# OpenRouter model for text generation
TEXT_MODEL = "openai/gpt-4o-mini"              # fast + cheap for text

# Image model (via OpenRouter with MEDIA_API_KEY)
IMAGE_MODEL = "black-forest-labs/flux-1.0"     # FLux 1.0 image generation

# Video model (via OpenRouter with MEDIA_API_KEY)
# Uses OpenRouter's supported video models
VIDEO_MODEL = "wan/wan-2.6"                    # wan2.6 video generation via OpenRouter

# ── Default fallbacks ──────────────────────────────────────
DEFAULT_TONE = "professional"

# ── Validation ─────────────────────────────────────────────
def validate_config():
    """Check that required keys are present. Return list of warnings."""
    warnings = []

    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "sk-or-v1-your-openrouter-text-key-here":
        warnings.append(
            "OPENROUTER_API_KEY (text) is missing or still set to the placeholder. "
            "Get a key at https://openrouter.ai/keys"
        )

    if not MEDIA_API_KEY or MEDIA_API_KEY == "sk-or-v1-your-media-openrouter-key-here":
        warnings.append(
            "MEDIA_API_KEY is missing or still set to the placeholder. "
            "Generate a dedicated key at https://openrouter.ai/keys for image & video generation."
        )

    return warnings
