
import os
import re
import logging

from urllib.parse import urlparse, parse_qsl

from telegram import Update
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

JOIN_URL = "https://t.me/addlist/E5DSp7q560o0MTk0"

# =====================================================
# APPROVED LINKS
# Only these URLs are allowed
# =====================================================

ALLOWED_LINKS = {
    # Gold Expert Fx Telegram links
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

# Avoid exposing API request URLs in logs
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.WARNING)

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

✅ Delete unauthorized links.
✅ Detect hidden hyperlinks.
✅ Detect links inside buttons.
✅ Scan photo and video captions.
✅ Scan edited messages.
✅ Admin messages are also checked.
✅ Multiple channel support.

🔒 Only approved links are allowed.

No membership verification required!
"""

# =====================================================
# START KEYBOARD
# =====================================================

def start_keyboard():

    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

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
        mailto:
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


# =====================================================
# URL NORMALIZATION
# =====================================================

def normalize_link(url):

    url = url.strip().rstrip(TRAILING_CHARACTERS)

    if not re.match(
        r"(?i)^(https?://|tg://|mailto:)",
        url
    ):
        url = "https://" + url

    parsed = urlparse(url)

    host = (parsed.hostname or "").lower()
    path = parsed.path or "/"

    if host in ("t.me", "telegram.me"):

        # Telegram usernames are case-insensitive.
        # Invite hashes and addlist codes preserve case.
        if not path.lower().startswith(("/+", "/addlist/")):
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
# EXTRACT ALL MESSAGE LINKS
# Normal URLs + Hidden Links + Button URLs
# =====================================================

def extract_links(message):

    links = set()

    text = message.text or message.caption or ""

    # 1. Visible URLs and website domains
    for match in LINK_PATTERN.findall(text):

        links.add(
            match.strip(TRAILING_CHARACTERS)
        )

    # 2. Hidden clickable text hyperlinks
    entities = (
        list(message.entities or [])
        + list(message.caption_entities or [])
    )

    for entity in entities:

        if entity.type == "text_link" and entity.url:
            links.add(entity.url)

    # 3. Inline keyboard button URLs
    markup = message.reply_markup

    if markup and getattr(markup, "inline_keyboard", None):

        for row in markup.inline_keyboard:

            for button in row:

                # Normal URL button
                if button.url:
                    links.add(button.url)

                # Login URL button
                if button.login_url and button.login_url.url:
                    links.add(button.login_url.url)

                # Telegram Web App button
                if button.web_app and button.web_app.url:
                    links.add(button.web_app.url)

    return links


# =====================================================
# MESSAGE MODERATION
# =====================================================

async def moderate_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    # New posts, edited posts and group messages
    message = (
        update.channel_post
        or update.edited_channel_post
        or update.message
        or update.edited_message
    )

    if not message:
        return

    # Ignore private bot conversations
    if message.chat.type not in (
        "channel",
        "group",
        "supergroup"
    ):
        return

    # Extract every supported link
    links = extract_links(message)

    if not links:
        return

    # Find unauthorized URLs
    unauthorized_links = [
        link
        for link in links
        if not is_allowed(link)
    ]

    if not unauthorized_links:

        logger.info(
            "Approved message | Chat ID: %s",
            message.chat.id
        )

        return

    # Delete complete message
    try:

        await context.bot.delete_message(
            chat_id=message.chat.id,
            message_id=message.message_id
        )

        logger.warning(
            "MESSAGE DELETED | Chat: %s | Unauthorized links: %s",
            message.chat.title or message.chat.id,
            unauthorized_links
        )

    except Exception as error:

        logger.error(
            "DELETE FAILED | Chat ID: %s | Error: %s",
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
            "BOT_TOKEN missing. Add BOT_TOKEN in Render Variables."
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

    # Inspect all Telegram updates
    app.add_handler(
        TypeHandler(
            Update,
            moderate_message
        ),
        group=1
    )

    logger.info("GOLD EXPERT FX LINK GUARD STARTED")
    logger.info("Membership verification: DISABLED")
    logger.info("Normal link detection: ENABLED")
    logger.info("Hidden hyperlink detection: ENABLED")
    logger.info("Button URL detection: ENABLED")
    logger.info("Edited message detection: ENABLED")
    logger.info("Multi-channel protection: ENABLED")

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()
