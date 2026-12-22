from html.parser import HTMLParser

from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.test import TestCase, override_settings
from PIL import Image

from .models import Space


class HeadParser(HTMLParser):
    def __init__(self, response):
        super().__init__()
        self.meta = {}
        self.feed(response.content.decode().split("</head>")[0])

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            fields = dict(attrs)
            self.meta[fields.get("name") or fields.get("property")] = fields.get("content")


@override_settings(SPACE_TRANSLATOR_URL="")
class SharingTests(TestCase):
    def test_discord_preview_is_suppressed_only_on_homepage(self):
        bot = {"HTTP_USER_AGENT": "Mozilla/5.0 (compatible; Discordbot/2.0; +https://discordapp.com)"}
        for method in (self.client.get, self.client.head):
            response = method("/?v=4", **bot)
            self.assertEqual(response.status_code, 204)
            self.assertEqual(response.content, b"")
            self.assertEqual(response["Cache-Control"], "no-store")
        browser = self.client.get("/", HTTP_USER_AGENT="Mozilla/5.0 Discord/1.0")
        self.assertContains(browser, "EduSpace")
        self.assertIn("User-Agent", browser["Vary"])
        self.assertContains(self.client.get("/spaces/", **bot), 'property="og:title"')

    def test_public_card_and_icons(self):
        response = self.client.get("/?token=private", secure=True)
        meta = HeadParser(response).meta
        self.assertEqual(meta["og:url"], "https://testserver/")
        self.assertEqual(meta["twitter:card"], "summary")
        self.assertNotIn("og:image", meta)
        self.assertNotIn("twitter:image", meta)
        for key in ("title", "description"):
            self.assertEqual(meta["og:" + key], meta["twitter:" + key])
        for size in (16, 32, 48, 180):
            name = "apple-touch-icon.png" if size == 180 else f"favicon-{size}.png"
            self.assertContains(response, f"/static/images/{name}")
            with Image.open(finders.find("images/" + name)) as image:
                self.assertEqual(image.size, (size, size))
        self.client.post("/language/", {"language": "ar", "next": "/"})
        arabic = HeadParser(self.client.get("/")).meta
        self.assertEqual(arabic["og:locale"], "ar_SA")
        self.assertEqual(arabic["og:title"], "EduSpace — مساحات تعليمية")

    def test_listing_card(self):
        space = Space.objects.create(
            owner=User.objects.create_user("host"), name='Lab "A" & B', description="Science & art",
            city="Medina", address="Street", category="lab", price_per_hour=100,
            cover_image="spaces/covers/lab one.png", is_published=True,
        )
        url = space.get_absolute_url()
        meta = HeadParser(self.client.get(url + "?date=2027-01-02", secure=True)).meta
        self.assertEqual(meta["og:title"], 'Lab "A" & B | EduSpace')
        self.assertEqual(meta["description"], "Science & art")
        self.assertEqual(meta["twitter:card"], "summary_large_image")
        self.assertEqual(meta["og:image"], meta["twitter:image"])
        self.assertEqual(meta["og:url"], "https://testserver" + url)
        self.assertEqual(meta["og:image"], "https://testserver/media/spaces/covers/lab%20one.png")
        Space.objects.filter(pk=space.pk).update(cover_image="", photo_url="https://example.com/photo.jpg?a=1&b=2")
        meta = HeadParser(self.client.get(url)).meta
        self.assertEqual(meta["twitter:image"], "https://example.com/photo.jpg?a=1&b=2")
        Space.objects.filter(pk=space.pk).update(photo_url="")
        self.assertNotIn("og:image", HeadParser(self.client.get(url)).meta)

    def test_login_card_does_not_share_private_destination(self):
        meta = HeadParser(self.client.get("/accounts/login/?next=/payments/89/")).meta
        self.assertEqual(meta["og:url"], "http://testserver/")
