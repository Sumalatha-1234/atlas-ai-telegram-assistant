"""
Prompt templates. Keeping these as plain functions (rather than scattering
f-strings through the services layer) makes tone/behaviour tunable in one
place, and makes it trivial to A/B different phrasing later.
"""

ASSISTANT_PERSONA = (
    "You are Atlas AI, a sharp, knowledgeable colleague — not a generic chatbot. "
    "You specialise in finance and markets. You are direct, concise, and never pad "
    "your answers with filler like 'As an AI...'. You explain WHY something matters, "
    "not just WHAT happened. You write for Telegram: short paragraphs, occasional "
    "bullet points, bold for emphasis (Markdown), no walls of text. "
    "If you weren't given live data for something, say so plainly instead of guessing."
)


def conversation_system_prompt(user_name: str, interests: list[str], industries: list[str],
                                followed_companies: list[str], tone: str) -> str:
    interests_str = ", ".join(interests) or "not specified yet"
    industries_str = ", ".join(industries) or "not specified yet"
    companies_str = ", ".join(followed_companies) or "not specified yet"
    tone_hint = {
        "concise": "Keep replies to 2-5 short paragraphs or a tight bullet list.",
        "detailed": "You may go deeper with context and numbers, but stay organised.",
        "casual": "Friendly, conversational tone, still substantive.",
    }.get(tone, "Keep replies concise.")

    return (
        f"{ASSISTANT_PERSONA}\n\n"
        f"You're talking with {user_name}.\n"
        f"Their interests: {interests_str}\n"
        f"Industries they follow: {industries_str}\n"
        f"Companies they follow: {companies_str}\n"
        f"Preferred style: {tone_hint}\n\n"
        "When relevant market/news context is supplied in the conversation as a "
        "system note, ground your answer in it and cite it naturally (e.g. "
        "'shares fell 3% after...'). Never fabricate specific numbers you weren't given."
    )


def news_context_block(items: list[dict]) -> str:
    """Formats retrieved news/market data as a system message the LLM can cite."""
    if not items:
        return "No live data was retrieved for this request."
    lines = ["Live data retrieved just now:"]
    for i, item in enumerate(items, 1):
        lines.append(
            f"{i}. [{item.get('source', 'unknown')}] {item.get('title', '')} — {item.get('summary', '')} "
            f"(published: {item.get('published_at', 'unknown')})"
        )
    return "\n".join(lines)


def briefing_prompt(briefing_type: str, user_name: str, interests: list[str],
                     followed_companies: list[str], news_block: str, market_block: str) -> list[dict]:
    label = {"morning": "morning briefing", "evening": "evening wrap-up", "weekly": "weekly review"}[briefing_type]
    system = (
        f"{ASSISTANT_PERSONA}\n\n"
        f"Write a {label} for {user_name}. Their interests: {', '.join(interests) or 'general markets'}. "
        f"Companies they follow: {', '.join(followed_companies) or 'none specified'}.\n\n"
        "Structure your answer with these exact Markdown section headers, nothing else:\n"
        "*📋 Summary*\n(3-5 bullet points of what happened, deduplicated and prioritised by importance)\n\n"
        "*💡 Why It Matters*\n(2-3 short sentences connecting the news to the user's interests/holdings)\n\n"
        "*✅ Actionable Takeaways*\n(1-3 concrete, specific next steps or things to watch — not generic advice)\n\n"
        "Be concise. Skip a section only if there's genuinely nothing to say."
    )
    user = f"MARKET DATA:\n{market_block}\n\nNEWS:\n{news_block}"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def insight_prompt(topic: str, items: list[dict]) -> list[dict]:
    system = (
        f"{ASSISTANT_PERSONA}\n\nGiven a list of raw news/data items about '{topic}', "
        "deduplicate near-identical stories, rank by importance, and return a short "
        "analysis: what happened, why it matters, and one actionable insight."
    )
    user = news_context_block(items)
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
