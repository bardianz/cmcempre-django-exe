from .content import get_site_content
from .models import ComicGroup, Favorite, SeoOverride, SeoSetting
from .subscriptions import current_subscription, has_active_subscription


def global_stats(request):
    return {
        'footer_groups': ComicGroup.objects.filter(is_active=True).order_by('order', 'name')[:6],
    }


def site_content(request):
    return {'site_content': get_site_content()}


def user_state(request):
    favorite_ids = set()
    subscription = None
    if request.user.is_authenticated:
        favorite_ids = set(
            Favorite.objects.filter(user=request.user).values_list('comic_id', flat=True)
        )
        subscription = current_subscription(request.user)
    return {
        'favorite_ids': favorite_ids,
        'current_subscription': subscription,
        'has_active_subscription': has_active_subscription(request.user),
    }


def seo(request):
    setting = SeoSetting.load()
    path = request.path
    override = SeoOverride.objects.filter(path=path, is_active=True).first()
    if override is None and not path.endswith('/'):
        override = SeoOverride.objects.filter(path=f'{path}/', is_active=True).first()
    return {'seo': setting, 'seo_override': override}
