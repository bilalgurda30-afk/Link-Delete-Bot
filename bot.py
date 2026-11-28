
import os
import re
import logging

from urllib.parse import urlparse, parse_qsl

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    TypeHandler,
    ContextTypes,
)

# =====================================================
# GOLD EXPERT FX LINK GUARD
# UNIVERSAL TELEGRAM LINK PROTECTION
# =====================================================

BOT_TOKEN = os.getenv(
    "BOT_TOKEN",
    "PASTE_BOT_TOKEN_HERE"
)

# =====================================================
# PROMOTIONAL LINKS
# =====================================================

JOIN_URL = "https://t.me/addlist/E5DSp7q560o0MTk0"

# =====================================================
# APPROVED LINKS
# Only these exact URLs are allowed
# =====================================================

ALLOWED_LINKS = {
    # Telegram links
    ("t.me", "/addlist/E5DSp7q560o0MTk0", ()),
    ("t.me", "/goldexpertfxofficial", ()),
    ("t.me", "/goldexpertfxcommunity", ()),

    # Telegram invite link
    ("telegram.me", "/+Ri2SC_TdIFY5NTI1", ()),

    # Broker Account Guide
    ("brokeraccountguide.com", "/", ()),
    ("www.brokeraccountguide.com", "/", ()),

    # Gold Expert Fx website
    ("goldexpertfx.com", "/", ()),
    ("goldexpertfx.com", "/", (("view", "desktop"),)),

    ("www.goldexpertfx.com", "/", ()),
    ("www.goldexpertfx.com", "/", (("view", "desktop"),)),
}

# =====================================================
# LOGGING
# =====================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("GoldExpertFxLinkGuard")

# =====================================================
# START MESSAGE
# =====================================================

WELCOME_TEXT = """
🔥 GOLD EXPERT FX COMMUNITY

Want 5–7 FREE Gold Signals Daily?

Join thousands of traders and never miss our daily XAUUSD trade ideas!

✨ Your Next Gold Opportunity Awaits!
"""

HOW_TO_USE = """
🛡️ GOLD EXPERT FX LINK GUARD

Protect your Telegram channel from unwanted links!

HOW TO USE:

1️⃣ Add this bot to your Telegram channel.

2️⃣ Make the bot an ADMINISTRATOR.

3️⃣ Enable DELETE MESSAGES permission.

4️⃣ That's it! Link protection starts automatically.

━━━━━━━━━━━━━━━━━━

🛡️ FEATURES

✅ Automatically delete unauthorized links.
✅ Detect hidden clickable hyperlinks.
✅ Scan text, photos, videos and captions.
✅ Check edited messages.
✅ Admin messages are also checked.
✅ Multiple channel support.

🔒 Only approved links are allowed.

No membership verification required!
"""

# =====================================================
# START BUTTON
# =====================================================

def start_keyboard():

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🚀 JOIN FREE NOW",
                url=JOIN_URL
            )
        ]
    ])


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(
        WELCOME_TEXT,
        reply_markup=start_keyboard()
    )

    await update.message.reply_text(
        HOW_TO_USE
    )

# =====================================================
# URL DETECTION
# =====================================================

LINK_PATTERN = re.compile(
    r"""(?ix)
    (?:
        https?://
        |
        tg://
        |
        www\.
        |
        t\.me/
        |
        telegram\.me/
    )
    [^\s<>"']+
    |
    (?<![@\w.-])
    (?:[a-z0-9-]+\.)+[a-z]{2,}
    (?:/[^\s<>"']*)?
    """
)

TRAILING_CHARACTERS = ".,!?;:)]}"


def normalize_link(url):

    url = url.strip().rstrip(TRAILING_CHARACTERS)

    if not re.match(r"(?i)^(https?://|tg://)", url):
        url = "https://" + url

    parsed = urlparse(url)

    host = (parsed.hostname or "").lower()
    path = parsed.path or "/"

    # Telegram usernames are case-insensitive.
    # Preserve case-sensitive invite/addlist hashes.
    if host in ("t.me", "telegram.me"):
        if path.lower() in (
            "/goldexpertfxofficial",
            "/goldexpertfxcommunity",
        ):
            path = path.lower()

    else:
        path = path.lower()

    query = tuple(sorted(parse_qsl(
        parsed.query,
        keep_blank_values=True
    )))

    return host, path, query


def is_allowed(url):

    try:
        return normalize_link(url) in ALLOWED_LINKS

    except Exception:
        return False

# =====================================================
# EXTRACT ALL LINKS
# Visible + Hidden hyperlinks
# =====================================================

def extract_links(message):

    links = set()

    text = message.text or message.caption or ""

    # Normal URLs and domain links
    for match in LINK_PATTERN.findall(text):

        links.add(
            match.strip(TRAILING_CHARACTERS)
        )

    # Telegram hidden clickable hyperlinks
    entities = (
        list(message.entities or [])
        +
        list(message.caption_entities or [])
    )

    for entity in entities:

        if entity.type == "text_link" and entity.url:

            links.add(entity.url)

    return links

# =====================================================
# MESSAGE MODERATION
# =====================================================

async def moderate_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    # Get supported messages
    message = (
        update.channel_post
        or update.edited_channel_post
        or update.message
        or update.edited_message
    )

    if not message:
        return

    # Only moderate channels and groups.
    # Do not moderate private bot conversations.
    if message.chat.type not in (
        "channel",
        "group",
        "supergroup"
    ):
        return

    # Extract links
    links = extract_links(message)

    if not links:
        return

    # Find unauthorized links
    unauthorized_links = [
        link
        for link in links
        if not is_allowed(link)
    ]

    if not unauthorized_links:
        logger.info(
            "Approved message | Chat: %s",
            message.chat.id
        )
        return

    # Delete entire message
    try:

        await context.bot.delete_message(
            chat_id=message.chat.id,
            message_id=message.message_id
        )

        logger.warning(
            "UNAUTHORIZED MESSAGE DELETED | "
            "Channel: %s | Links: %s",
            message.chat.title or message.chat.id,
            unauthorized_links
        )

    except Exception as error:

        logger.error(
            "DELETE FAILED | Chat: %s | Error: %s",
            message.chat.id,
            error
        )

# =====================================================
# MAIN APPLICATION
# =====================================================

def main():

    if (
        not BOT_TOKEN
        or BOT_TOKEN == "PASTE_BOT_TOKEN_HERE"
    ):
        raise ValueError(
            "BOT_TOKEN is missing. Configure it in Render Variables."
        )

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    # Start command
    app.add_handler(
        CommandHandler("start", start)
    )

    # Receive and inspect Telegram updates
    app.add_handler(
        TypeHandler(
            Update,
            moderate_message
        )
    )

    logger.info(
        "GOLD EXPERT FX LINK GUARD STARTED"
    )

    logger.info(
        "Membership verification: DISABLED"
    )

    logger.info(
        "Hidden link detection: ENABLED"
    )

    logger.info(
        "Multi-channel protection: ENABLED"
    )

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


# =====================================================
# RUN BOT
# =====================================================

if __name__ == "__main__":
    main()
