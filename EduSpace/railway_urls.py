"""Serve only raster images from the public venue upload directories."""
from django.core.files.storage import default_storage
from django.http import Http404
from django.shortcuts import redirect
from django.urls import re_path
from django.views.decorators.http import require_safe

from .urls import urlpatterns as site_urls


@require_safe
def venue_image(request, folder, filename):
    # Keep existing /media/ links working with the private bucket.
    name = f"spaces/{folder}/{filename}"
    if not default_storage.exists(name):
        raise Http404
    return redirect(default_storage.url(name))


urlpatterns = [
    re_path(r"^media/spaces/(?P<folder>covers|gallery)/(?P<filename>[^/\\]+\.(?i:jpe?g|png|webp|gif|avif))$", venue_image),
    *site_urls,
]
