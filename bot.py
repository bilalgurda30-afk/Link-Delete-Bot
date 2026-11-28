
import os
import re
import logging
from urllib.parse import urlparse, parse_qsl

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.constants import ChatMemberStatus
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ChatMemberHandler,
    TypeHandler,
    ContextTypes,
)

# =====================================================
# GOLD EXPERT FX UNIVERSAL LINK DELETE BOT
# =====================================================

BOT_TOKEN = os.getenv("BOT_TOKEN", "PASTE_BOT_TOKEN_HERE")

REQUIRED_CHANNEL = "@GoldExpertFxCommunity"

JOIN_URL = "https://t.me/addlist/E5DSp7q560o0MTk0"

# =====================================================
# APPROVED LINKS
# =====================================================

ALLOWED_LINKS = {
    ("t.me", "/addlist/e5dsp7q560o0mtk0", ()),
    ("t.me", "/goldexpertfxofficial", ()),
    ("t.me", "/goldexpertfxcommunity", ()),

    ("telegram.me", "/+Ri2SC_TdIFY5NTI1", ()),

    ("brokeraccountguide.com", "/", ()),
    ("www.brokeraccountguide.com", "/", ()),

    ("goldexpertfx.com", "/", ()),
    ("goldexpertfx.com", "/", (("view", "desktop"),)),

    ("www.goldexpertfx.com", "/", ()),
    ("www.goldexpertfx.com", "/", (("view", "desktop"),)),
}

# =====================================================
# LOGGING
# =====================================================

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO,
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

INSTRUCTION_TEXT = """
🛡️ HOW TO USE LINK DELETE BOT

Want to protect your Telegram channel from unwanted links?

1️⃣ First, click JOIN FREE NOW and join Gold Expert Fx Community.

2️⃣ Return here and tap I HAVE JOINED to verify your membership.

3️⃣ Add this bot to your Telegram channel as an administrator.

4️⃣ Give the bot Delete Messages permission.

✅ That's it! Your channel is protected.

🔒 Unauthorized links, hidden hyperlinks and spam URLs will automatically be deleted.

⚠️ Only approved links are allowed.
"""

def welcome_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🚀 JOIN FREE NOW",
                url=JOIN_URL
            )
        ]
    ])


def verification_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🚀 JOIN FREE NOW",
                url=JOIN_URL
            )
        ],
        [
            InlineKeyboardButton(
                "✅ I HAVE JOINED",
                callback_data="verify_membership"
            )
        ]
    ])

# =====================================================
# MEMBERSHIP VERIFICATION
# =====================================================

async def check_membership(bot, user_id):

    try:
        member = await bot.get_chat_member(
            chat_id=REQUIRED_CHANNEL,
            user_id=user_id
        )

        if member.status in (
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.CREATOR,
        ):
            return True

        if (
            member.status == ChatMemberStatus.RESTRICTED
            and member.is_member
        ):
            return True

        return False

    except Exception as error:
        logger.error("Membership verification error: %s", error)
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        WELCOME_TEXT,
        reply_markup=welcome_keyboard()
    )

    await update.message.reply_text(
        INSTRUCTION_TEXT,
        reply_markup=verification_keyboard()
    )


async def verify_membership(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    if await check_membership(context.bot, user_id):

        await query.message.reply_text(
            "🎉 MEMBERSHIP VERIFIED!\n\n"
            "You can now add this bot to your Telegram channel.\n\n"
            "1. Add the bot as administrator.\n"
            "2. Enable Delete Messages permission.\n\n"
            "🛡️ Gold Expert Fx Link Guard is ready!"
        )

    else:

        await query.message.reply_text(
            "❌ MEMBERSHIP NOT FOUND!\n\n"
            "Please join Gold Expert Fx Community first.\n"
            "Then tap I HAVE JOINED again.",
            reply_markup=verification_keyboard()
        )

# =====================================================
# BOT CHANNEL ADMIN STATUS
# =====================================================

async def bot_membership_changed(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    change = update.my_chat_member

    if not change:
        return

    new_status = change.new_chat_member.status
    old_status = change.old_chat_member.status

    if new_status == old_status:
        return

    # Process only when bot becomes an administrator
    if new_status != ChatMemberStatus.ADMINISTRATOR:
        return

    inviter = change.from_user

    # Check whether the person adding the bot joined
    # Gold Expert Fx Community.
    if not await check_membership(context.bot, inviter.id):

        try:
            await context.bot.send_message(
                inviter.id,
                "❌ ACCESS DENIED!\n\n"
                "Join Gold Expert Fx Community first "
                "before adding this bot.\n\n"
                "🚀 JOIN FREE NOW:\n" + JOIN_URL
            )
        except Exception:
            logger.warning(
                "Could not DM the person who added the bot."
            )

        try:
            await context.bot.leave_chat(change.chat.id)
        except Exception as error:
            logger.error("Unable to leave channel: %s", error)

        return

    # Verify delete permission
    permissions = change.new_chat_member

    if not getattr(permissions, "can_delete_messages", False):

        try:
            await context.bot.send_message(
                inviter.id,
                "⚠️ BOT PERMISSION MISSING!\n\n"
                "Please enable Delete Messages permission "
                "for the bot in:\n"
                f"{change.chat.title}"
            )
        except Exception:
            pass

        return

    try:
        await context.bot.send_message(
            inviter.id,
            "✅ CHANNEL PROTECTION ACTIVATED!\n\n"
            f"Channel: {change.chat.title}\n\n"
            "🛡️ Unauthorized links will be deleted."
        )
    except Exception:
        logger.info("Activation notification could not be sent.")

# =====================================================
# URL NORMALIZATION
# =====================================================

def normalize_link(url):

    url = url.strip().rstrip(".,!?;:)]}")

    if not re.match(r"(?i)^https?://", url):
        url = "https://" + url

    parsed = urlparse(url)

    host = (parsed.hostname or "").lower()
    path = parsed.path or "/"

    if host in ("t.me", "telegram.me"):
        # Telegram usernames are case-insensitive.
        # Invite hashes remain case-sensitive.
        if not path.startswith("/+"):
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
# LINK EXTRACTION
# =====================================================

LINK_PATTERN = re.compile(
    r"""(?ix)
    (?:
        https?://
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


def extract_links(message):

    links = set()

    text = message.text or message.caption or ""

    # Visible URLs and domains
    for match in LINK_PATTERN.findall(text):
        links.add(match.strip(".,!?;:)]}"))

    # Hidden clickable hyperlinks
    entities = (
        list(message.entities or [])
        + list(message.caption_entities or [])
    )

    for entity in entities:

        if entity.type == "text_link" and entity.url:
            links.add(entity.url)

    return links

# =====================================================
# AUTOMATIC LINK DELETION
# =====================================================

async def moderate_messages(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    message = (
        update.channel_post
        or update.edited_channel_post
        or update.message
        or update.edited_message
    )

    if not message:
        return

    links = extract_links(message)

    if not links:
        return

    unauthorized_links = [
        link for link in links
        if not is_allowed(link)
    ]

    if not unauthorized_links:
        return

    try:

        await context.bot.delete_message(
            chat_id=message.chat.id,
            message_id=message.message_id
        )

        logger.warning(
            "MESSAGE DELETED | Chat: %s | Links: %s",
            message.chat.title or message.chat.id,
            unauthorized_links
        )

    except Exception as error:

        logger.error(
            "DELETE ERROR | Chat: %s | Error: %s",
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
        raise ValueError("Please configure BOT_TOKEN first.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        CallbackQueryHandler(
            verify_membership,
            pattern="^verify_membership$"
        )
    )

    app.add_handler(
        ChatMemberHandler(
            bot_membership_changed,
            ChatMemberHandler.MY_CHAT_MEMBER
        )
    )

    # Scan channel posts, edited posts and group messages
    app.add_handler(
        TypeHandler(Update, moderate_messages),
        group=1
    )

    logger.info(
        "🔥 GOLD EXPERT FX LINK GUARD STARTED"
    )

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()
