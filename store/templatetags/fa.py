from datetime import date, datetime

from django import template
from django.utils import timezone

register = template.Library()

FA_DIGITS = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')

GREGORIAN_DAYS_IN_MONTH = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]


def gregorian_to_jalali(gy, gm, gd):
    """تبدیل تاریخ میلادی به شمسی (الگوریتم استاندارد بدون وابستگی خارجی)."""
    if gy > 1600:
        jy = 979
        gy -= 1600
    else:
        jy = 0
        gy -= 621

    gy2 = gy + 1 if gm > 2 else gy
    days = (
        (365 * gy)
        + ((gy2 + 3) // 4)
        - ((gy2 + 99) // 100)
        + ((gy2 + 399) // 400)
        - 80
        + gd
        + GREGORIAN_DAYS_IN_MONTH[gm - 1]
    )

    jy += 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461

    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365

    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + (days - 186) % 30

    return jy, jm, jd


@register.filter
def fa_int(value):
    try:
        number = f'{int(value):,}'
    except (TypeError, ValueError):
        number = str(value)
    return number.translate(FA_DIGITS)


@register.filter
def jdate(value, fmt='Y/m/d'):
    """نمایش تاریخ/ساعت به شمسی با پشتیبانی از Y، y، m، n، d، j، H، G، i و s."""
    if not value:
        return ''
    if isinstance(value, str):
        return value
    if not isinstance(value, (date, datetime)):
        return value

    if isinstance(value, datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        hour, minute, second = value.hour, value.minute, value.second
        gy, gm, gd = value.year, value.month, value.day
    else:
        hour = minute = second = 0
        gy, gm, gd = value.year, value.month, value.day

    jy, jm, jd = gregorian_to_jalali(gy, gm, gd)

    replacements = {
        'Y': f'{jy:04d}',
        'y': f'{jy % 100:02d}',
        'm': f'{jm:02d}',
        'n': str(jm),
        'd': f'{jd:02d}',
        'j': str(jd),
        'H': f'{hour:02d}',
        'G': str(hour),
        'i': f'{minute:02d}',
        's': f'{second:02d}',
    }

    result = ''.join(replacements.get(char, char) for char in fmt)
    return result.translate(FA_DIGITS)
