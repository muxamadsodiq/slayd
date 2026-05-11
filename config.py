BOT_TOKEN = ""
GROQ_API_KEY = ""

PREVIEWS_DIR = "previews"
OUTPUTS_DIR = "outputs"
DATA_DIR = "data"
DB_PATH = "data/slidebot.db"

# Telegram user IDs that can use /stats, /broadcast, and receive support tickets.
# Replace with your own Telegram numeric id(s).
ADMIN_IDS: list[int] = []

# Operator chat id (where support tickets are forwarded). Use any admin id.
SUPPORT_CHAT_ID: int | None = None

# Quota policy
FREE_MONTHLY_QUOTA = 99999
TIER_QUOTAS = {
    "free": 99999,
    "standard": 30,
    "premium": 9999,
    "business": 99999,
}
TIER_SLIDE_LIMITS = {
    "free": 10,
    "standard": 20,
    "premium": 50,
    "business": 100,
}
TIER_FILE_MB = {
    "free": 5,
    "standard": 20,
    "premium": 50,
    "business": 200,
}
REFERRAL_BONUS = 1  # bonus quota per invited user

# Payment info (placeholders — no real gateway)
PAYMENT_PHONE = "+998 90 000 00 00"
PAYMENT_CARD = "8600 0000 0000 0000"

# Bot username (used in referral deep links). Set to your real @username.
BOT_USERNAME = "Vpnn_botme_bot"
