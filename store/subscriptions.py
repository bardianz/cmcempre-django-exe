from django.utils import timezone

from .models import Subscription


def current_subscription(user):
    if not user or not user.is_authenticated:
        return None
    return Subscription.objects.filter(
        user=user, status='active', expires_at__gt=timezone.now()
    ).select_related('plan').order_by('-expires_at').first()


def has_active_subscription(user):
    if not user or not user.is_authenticated:
        return False
    if user.is_staff:
        return True
    return Subscription.objects.filter(
        user=user, status='active', expires_at__gt=timezone.now()
    ).exists()
