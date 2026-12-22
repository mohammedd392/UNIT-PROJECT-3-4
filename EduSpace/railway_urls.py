"""Serve only raster images from the public venue upload directories."""
from django.conf import settings
from django.http import FileResponse, Http404
from django.urls import re_path
from django.views.decorators.http import require_safe

from .urls import urlpatterns as site_urls


@require_safe
def venue_image(request, folder, filename):
    path = settings.MEDIA_ROOT / "spaces" / folder / filename
    if not path.is_file() or path.is_symlink():
        raise Http404
    response = FileResponse(path.open("rb"))
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return response


urlpatterns = [
    re_path(r"^media/spaces/(?P<folder>covers|gallery)/(?P<filename>[^/\\]+\.(?i:jpe?g|png|webp|gif|avif))$", venue_image),
    *site_urls,
]
