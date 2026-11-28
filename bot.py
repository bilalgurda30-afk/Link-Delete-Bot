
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
# CONFIGURATION
# =====================================================

BOT_TOKEN = os.getenv("BOT_TOKEN", "PASTE_BOT_TOKEN_HERE")

# Membership verification channel
REQUIRED_CHANNEL = "@GoldExpertFxCommunity"

# Your promotional invite link
JOIN_URL = "https://t.me/addlist/E5DSp7q560o0MTk0"

# =====================================================
# APPROVED LINKS
# =====================================================

ALLOWED_LINKS = {
    ("t.me", "/addlist/e5dsp7q560o0mtk0", ()),
    ("t.me", "/goldexpertfxofficial", ()),
    ("t.me", "/goldexpertfxcommunity", ()),

    # Invite hash is case-sensitive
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

logger = logging.getLogger("GoldExpertFxBot")

# =====================================================
# WELCOME MESSAGE
# =====================================================

WELCOME_TEXT = """
🔥 GOLD EXPERT FX COMMUNITY

Want 5–7 FREE Gold Signals Daily?

Join thousands of traders and never miss our daily XAUUSD trade ideas!

✨ Your Next Gold Opportunity Awaits!
"""

HOW_TO_USE = """
🛡️ HOW TO USE LINK DELETE BOT

Want to protect your Telegram channel from unwanted links?

1️⃣ First, click JOIN FREE NOW above and join Gold Expert Fx Community.

2️⃣ Return here and tap I HAVE JOINED to verify your membership.

3️⃣ Add this bot to your Telegram channel as an administrator.

4️⃣ Give the bot Delete Messages permission.

✅ That's it! The bot will automatically delete unauthorized links, including hidden clickable hyperlinks.

⚠️ Only approved links are allowed. All other links will be deleted.
"""

def join_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🚀 JOIN FREE NOW",
                url=JOIN_URL
            )
        ]
    ])


def verify_keyboard():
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
                callback_data="verify_join"
            )
        ]
    ])


# =====================================================
# MEMBERSHIP VERIFICATION
# =====================================================

async def is_member(bot, user_id):

    try:
        member = await bot.get_chat_member(
            chat_id=REQUIRED_CHANNEL,
            user_id=user_id
        )

        return (
            member.status in (
                ChatMemberStatus.MEMBER,
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.OWNER,
            )
            or (
                member.status == ChatMemberStatus.RESTRICTED
                and member.is_member
            )
        )

    except Exception as error:
        logger.error("Membership check failed: %s", error)
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user

    await update.message.reply_text(
        WELCOME_TEXT,
        reply_markup=join_keyboard()
    )

    await update.message.reply_text(
        HOW_TO_USE,
        reply_markup=verify_keyboard()
    )


async def verify_join(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    if await is_member(context.bot, user_id):

        await query.message.reply_text(
            "🎉 MEMBERSHIP VERIFIED!\n\n"
            "You can now add Gold Expert Fx Link Guard "
            "to your Telegram channel.\n\n"
            "Make the bot an administrator and enable "
            "Delete Messages permission.\n\n"
            "🛡️ Your channel protection is ready!"
        )

    else:

        await query.message.reply_text(
            "❌ Membership not found!\n\n"
            "Please join Gold Expert Fx Community first, "
            "then tap I HAVE JOINED again.",
            reply_markup=verify_keyboard()
        )


# =====================================================
# BOT ADDED TO A CHANNEL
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

    if new_status not in (
        ChatMemberStatus.ADMINISTRATOR,
        ChatMemberStatus.MEMBER,
    ):
        return

    if old_status == new_status:
        return

    inviter = change.from_user

    if not await is_member(context.bot, inviter.id):

        try:
            await context.bot.send_message(
                inviter.id,
                "❌ You must join Gold Expert Fx Community "
                "before adding this bot to your channel.\n\n"
                "🚀 JOIN FREE NOW:\n" + JOIN_URL
            )
        except Exception:
            pass

        try:
            await context.bot.leave_chat(change.chat.id)
        except Exception as error:
            logger.error("Could not leave channel: %s", error)

        return

    if new_status == ChatMemberStatus.ADMINISTRATOR:

        permissions = change.new_chat_member

        if not permissions.can_delete_messages:
            try:
                await context.bot.send_message(
                    inviter.id,
                    "⚠️ Please enable Delete Messages permission "
                    "for this bot in your channel."
                )
            except Exception:
                pass
        else:
            try:
                await context.bot.send_message(
                    inviter.id,
                    "✅ Gold Expert Fx Link Guard activated!\n\n"
                    f"Channel: {change.chat.title}\n"
                    "Unauthorized links and hidden links "
                    "will be deleted."
                )
            except Exception:
                pass


# =====================================================
# LINK DETECTION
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


def normalize_link(url):

    url = url.strip().rstrip(".,!?;:)]}")

    if not re.match(r"(?i)^https?://", url):
        url = "https://" + url

    parsed = urlparse(url)

    host = (parsed.hostname or "").lower()
    path = parsed.path or "/"

    if host in ("t.me", "telegram.me"):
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


def extract_links(message):

    links = set()

    text = message.text or message.caption or ""

    # Normal visible URLs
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

async def moderate(update: Update, context: ContextTypes.DEFAULT_TYPE):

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

    unauthorized = [
        link for link in links
        if not is_allowed(link)
    ]

    if not unauthorized:
        return

    try:

        await context.bot.delete_message(
            chat_id=message.chat.id,
            message_id=message.message_id
        )

        logger.warning(
            "Deleted unauthorized links | Chat: %s | Links: %s",
            message.chat.title or message.chat.id,
            unauthorized
        )

    except Exception as error:

        logger.error(
            "Delete failed | Chat: %s | Error: %s",
            message.chat.id,
            error
        )


# =====================================================
# MAIN
# =====================================================

def main():

    if not BOT_TOKEN or BOT_TOKEN == "PASTE_BOT_TOKEN_HERE":
        raise ValueError("Please configure BOT_TOKEN.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))

    app.add_handler(
        CallbackQueryHandler(
            verify_join,
            pattern="^verify_join$"
        )
    )

    app.add_handler(
        ChatMemberHandler(
            bot_membership_changed,
            ChatMemberHandler.MY_CHAT_MEMBER
        )
    )

    # Inspect all other Telegram updates
    app.add_handler(
        TypeHandler(Update, moderate),
        group=1
    )

    logger.info("Gold Expert Fx Link Guard is running!")

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()
