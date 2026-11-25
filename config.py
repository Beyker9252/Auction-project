from pathlib import Path
from enum import Enum

DB_PATH = Path(__file__).resolve().parent / "aucDB.db"

ID_PATTERN = r"^[a-z0-9]{8}$"

DEFAULT_AVATAR_PATH = "static/avatars/default.jpg"
DEFAULT_ICON_PATH = "static/icons/default.jpg"
AVATAR_DIR = "static/avatars"
ICON_DIR = "static/icons"

DEFAULT_COLOR = "#d3d3d3"
DEFAULT_WEIGHT = 1

GIFT_COOLDOWN = 2 #hours
BACKGROUND_WORKER_COOLDOWN = 5 #seconds

SECRET_KEY = "generate-your-custom-secret-key"
# SECRET_KEY = "3515da76f9cd6fefbc302548947520aea57864bd873730b35ffc964eec359424"
ALGORITHM = "HS256"
ACCESS_TOKEN_TIME = 7 * 60 * 24 # 7 дней

class LotStatus(str, Enum):
    ACTIVE = "active"
    SOLD = "sold"
    CANCELLED = "cancelled"

class ItemType(str, Enum):
    REGULAR = "regular"
    ITEM_CASE = "item_case"
    CURRENCY_CASE = "currency_case"
    CURRENCY_COUPON = "currency_coupon"
