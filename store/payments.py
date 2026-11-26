import json
import urllib.error
import urllib.request

from django.conf import settings


ZIBAL_REQUEST_URL = 'https://gateway.zibal.ir/v1/request'
ZIBAL_VERIFY_URL = 'https://gateway.zibal.ir/v1/verify'
ZIBAL_START_URL = 'https://gateway.zibal.ir/start/{track_id}'


class ZibalError(Exception):
    """Raised when the Zibal gateway cannot start or verify a payment."""


def _merchant():
    merchant = getattr(settings, 'ZIBAL_MERCHANT_ID', '') or 'zibal'
    return merchant.strip()


def _post(url, payload):
    body = json.dumps(payload).encode('utf-8')
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'User-Agent': 'ComicEmpire/1.0',
        },
        method='POST',
    )
    timeout = getattr(settings, 'ZIBAL_TIMEOUT', 20)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode('utf-8')
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read().decode('utf-8')
        except Exception:
            raw = ''
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ZibalError('ارتباط با درگاه زیبال برقرار نشد؛ لطفاً دوباره تلاش کنید.') from exc

    try:
        return json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise ZibalError('پاسخ نامعتبر از درگاه زیبال دریافت شد.') from exc


def request_payment(amount_rial, callback_url, description='', order_id=None, mobile=None):
    """Create a Zibal payment and return its track id."""
    amount = int(amount_rial)
    if amount <= 0:
        raise ZibalError('مبلغ پرداخت نامعتبر است.')

    payload = {
        'merchant': _merchant(),
        'amount': amount,
        'callbackUrl': callback_url,
        'description': description or 'خرید اشتراک کمیک امپایر',
    }
    if order_id is not None:
        payload['orderId'] = str(order_id)
    if mobile:
        payload['mobile'] = mobile

    result = _post(ZIBAL_REQUEST_URL, payload)
    if result.get('result') != 100 or not result.get('trackId'):
        raise ZibalError(result.get('message') or 'ایجاد تراکنش در درگاه زیبال ناموفق بود.')
    return str(result['trackId'])


def verify_payment(track_id):
    """Verify a Zibal payment and return the gateway response."""
    try:
        track = int(track_id)
    except (TypeError, ValueError) as exc:
        raise ZibalError('شناسه تراکنش نامعتبر است.') from exc

    result = _post(ZIBAL_VERIFY_URL, {'merchant': _merchant(), 'trackId': track})
    if result.get('result') not in (100, 201):
        raise ZibalError(result.get('message') or 'تأیید پرداخت در درگاه زیبال ناموفق بود.')
    return result


def gateway_url(track_id):
    return ZIBAL_START_URL.format(track_id=track_id)
