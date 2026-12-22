"""Build public, language-aware previews without sharing private URLs."""
from django import template
from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from django.utils.encoding import filepath_to_uri
from django.utils.text import Truncator
from django.utils.translation import get_language

register = template.Library()


@register.inclusion_tag("partials/sharing_card.html", takes_context=True)
def sharing_card(context):
    request = context["request"]
    view = getattr(request.resolver_match, "view_name", "")
    arabic = (get_language() or "en").startswith("ar")
    title = "EduSpace — مساحات تعليمية" if arabic else "EduSpace — Learning spaces"
    description = (
        "اكتشف قاعات التدريب والفصول والمعامل واحجز المساحة المناسبة لدورتك أو ورشتك."
        if arabic else
        "Find and book classrooms, training halls and labs for your next course or workshop."
    )
    path = reverse("spaces:home")
    brand = static("images/eduspace-share.png")
    image = brand
    space = context.get("space")
    if view == "spaces:list":
        path = reverse("spaces:list")
        title = "استكشف الأماكن التعليمية | EduSpace" if arabic else "Browse learning spaces | EduSpace"
    elif view == "spaces:detail" and space and space.is_published and not space.pending_approval:
        path = space.get_absolute_url()
        title = f"{space.display_name} | EduSpace"
        description = Truncator(" ".join(space.display_description.split())).chars(180) or description
        if space.cover_image:
            # The /media/ route resolves a fresh signed bucket URL for every visit.
            image = settings.MEDIA_URL + filepath_to_uri(space.cover_image.name)
        elif space.photo_url.startswith(("https://", "http://")):
            image = space.photo_url

    return {
        "title": title,
        "description": description,
        "url": request.build_absolute_uri(path),
        "image": request.build_absolute_uri(image),
        "image_alt": "EduSpace" if image == brand else space.display_name,
        "brand_image": image == brand,
        "locale": "ar_SA" if arabic else "en_US",
    }
