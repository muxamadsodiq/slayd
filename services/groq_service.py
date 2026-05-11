import asyncio
import json
import logging
import re

from groq import Groq

from config import GROQ_API_KEY

logger = logging.getLogger(__name__)

_client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = (
    "You are a professional presentation content creator. "
    "Return ONLY a valid JSON array. No markdown. No explanation. "
    "No code blocks. No backticks."
)

LANGUAGE_NAMES = {
    "uz": "Uzbek (O'zbek tilida)",
    "ru": "Russian (на русском языке)",
    "en": "English",
}


def _build_user_prompt(topic: str, slide_count: int, language: str,
                       words_per_slide: int, with_images: bool,
                       source_text: str | None = None) -> str:
    language_name = LANGUAGE_NAMES.get(language, "English")

    image_field = ""
    image_rule = ""
    if with_images:
        image_field = (
            ', "image_prompt": "short ENGLISH keyword phrase describing the visual"'
        )
        image_rule = (
            "\nThe image_prompt field MUST always be in English (4-8 vivid words, "
            "no punctuation) so it works with an image generator."
        )

    base = (
        f"Create a professional presentation about '{topic}' with exactly {slide_count} slides.\n"
        f"Generate ALL text content in {language_name}.\n"
        f"Each slide's 'content' field must be approximately {words_per_slide} words "
        "(informative, well-structured sentences — do NOT use bullet markers like '-' or '*').\n"
    )

    if source_text:
        base += (
            "\nBase the slide content on the SOURCE TEXT below. Summarize, restructure "
            "and split it across slides logically. Do not invent unrelated facts.\n"
            f"\nSOURCE TEXT:\n\"\"\"\n{source_text[:18000]}\n\"\"\"\n"
        )

    return (
        base
        + "\nReturn ONLY a raw JSON array in this exact format:\n"
        + "[\n"
        + '  {"slide": 1, "title": "...", "content": "..."' + image_field + "},\n"
        + '  {"slide": 2, "title": "...", "content": "..."' + image_field + "},\n"
        + "  ...\n"
        + "]\n"
        + "Slide 1 must be an introduction. Last slide must be a conclusion."
        + image_rule
    )


def _extract_json_array(text: str) -> str:
    """Best-effort extraction of the JSON array from a model response."""
    cleaned = text.strip()

    # Strip ```json ... ``` or ``` ... ``` fences if the model added them anyway.
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\n?", "", cleaned)
        cleaned = re.sub(r"\n?```$", "", cleaned)
        cleaned = cleaned.strip()

    # Fall back to grabbing the first [...] block.
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]

    return cleaned


def _call_groq_sync(topic: str, slide_count: int, language: str,
                    words_per_slide: int, with_images: bool,
                    source_text: str | None = None) -> str:
    response = _client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": _build_user_prompt(
                    topic, slide_count, language, words_per_slide, with_images,
                    source_text,
                ),
            },
        ],
        temperature=0.7,
        max_tokens=4096,
    )
    return response.choices[0].message.content


async def generate_slides(topic: str, slide_count: int, language: str = "en",
                          words_per_slide: int = 60, with_images: bool = False,
                          source_text: str | None = None) -> list:
    """Generate slide content using Groq. Retries once on parse failure.

    If `source_text` is provided, the model is told to base the slides on that
    text rather than free-form generating about the topic.
    """
    last_error: Exception | None = None

    for attempt in range(2):
        try:
            raw = await asyncio.to_thread(
                _call_groq_sync, topic, slide_count, language,
                words_per_slide, with_images, source_text,
            )
            payload = _extract_json_array(raw)
            slides = json.loads(payload)

            if not isinstance(slides, list) or not slides:
                raise ValueError("Groq returned an empty or non-list payload")

            normalized: list[dict] = []
            for idx, item in enumerate(slides, start=1):
                if not isinstance(item, dict):
                    raise ValueError(f"Slide {idx} is not an object")
                normalized.append(
                    {
                        "slide": int(item.get("slide", idx)),
                        "title": str(item.get("title", f"Slide {idx}")).strip(),
                        "content": str(item.get("content", "")).strip(),
                        "image_prompt": (
                            str(item.get("image_prompt", "")).strip()
                            if with_images else ""
                        ),
                    }
                )
            return normalized

        except Exception as exc:  # noqa: BLE001 — we re-raise after retry
            last_error = exc
            logger.warning("Groq attempt %s failed: %s", attempt + 1, exc)
            await asyncio.sleep(1)

    raise Exception(f"Failed to generate slides: {last_error}")


async def suggest_topic_from_text(text: str, language: str = "uz") -> str:
    """Ask Groq for a single concise topic line summarising a long text block."""
    snippet = text[:3000]
    prompt = (
        "Below is a body of text. Return a single concise presentation title "
        f"(max 6 words) in {LANGUAGE_NAMES.get(language, 'English')}. "
        "Return ONLY the title, no quotes, no explanation.\n\n"
        f"TEXT:\n{snippet}"
    )

    def _call():
        resp = _client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=60,
        )
        return resp.choices[0].message.content.strip()

    try:
        title = await asyncio.to_thread(_call)
        return title.strip('"\' \n')[:80] or "Presentation"
    except Exception as exc:  # noqa: BLE001
        logger.warning("Topic suggestion failed: %s", exc)
        return "Presentation"


async def suggest_slide_count_from_text(text: str) -> int:
    """Ask Groq for a sensible slide count based on source length and structure."""
    snippet = text[:12000]
    prompt = (
        "You are estimating how many presentation slides are needed for a source text. "
        "Return ONLY one integer from 3 to 20. "
        "Use fewer slides for short text and more for long structured text.\n\n"
        f"TEXT:\n{snippet}"
    )

    def _call():
        resp = _client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=10,
        )
        return resp.choices[0].message.content.strip()

    try:
        raw = await asyncio.to_thread(_call)
        match = re.search(r"\d+", raw)
        if match:
            value = int(match.group())
            return max(3, min(20, value))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Slide count suggestion failed: %s", exc)

    approx = max(3, min(20, len(text) // 900))
    return approx
