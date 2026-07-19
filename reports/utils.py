import requests
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

def send_bale_message(text):
    """
    ارسال پیام به ربات بله
    در صورت عدم تنظیم توکن یا chat_id یا خطا، False برمی‌گرداند.
    """
    token = getattr(settings, 'BALE_BOT_TOKEN', None)
    chat_id = getattr(settings, 'BALE_CHAT_ID', None)
  

    if not token or not chat_id:
        logger.warning("Bale token or chat_id not configured.")
        return False

    url = getattr(settings, 'URL', None)
    payload = {
        'chat_id': chat_id,
        'text': text,
        'parse_mode': 'HTML',
    }

    try:
        
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        logger.info(f"Bale message sent: {resp.json()}")
        return True
    except requests.exceptions.RequestException as e:
        logger.error(f"Bale send failed: {e}")
        return False