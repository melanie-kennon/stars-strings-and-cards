"""Tests for Stars, Strings & Cards. Run with: python3 test_app.py"""

import os
import shutil
import tempfile
import unittest
from zipfile import ZipFile

# Demo logins only exist for these tests. The live site has none.
os.environ["ALLOW_DEMO_LOGINS"] = "1"
os.environ["ADMIN_PASSWORD"] = "admin123"

from app import app, init_db


class VeilBetweenTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        app.config["DATABASE"] = os.path.join(self.tmpdir, "test.db")
        app.config["TESTING"] = True
        with app.app_context():
            init_db()
        self.client = app.test_client()

    def tearDown(self):
        shutil.rmtree(self.tmpdir)

    def login(self, email, password):
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )

    def test_home_loads_with_packages_and_prices(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Stars, Strings &amp; Cards", res.data)  # & is HTML-escaped in the page
        self.assertIn(b"Pendulum", res.data)
        self.assertIn(b"Tarot", res.data)
        self.assertIn(b"Astrology", res.data)
        self.assertIn(b"$5", res.data)
        self.assertIn(b"$12", res.data)
        self.assertIn(b"$18", res.data)
        self.assertIn(b"$25", res.data)
        self.assertIn(b"$45", res.data)
        self.assertIn(b"$35", res.data)
        self.assertIn(b"$60", res.data)
        self.assertIn(b"not guaranteed predictions", res.data)

    def test_reading_pages_load(self):
        for kind in ("christmas", "pendulum", "tarot", "astrology"):
            res = self.client.get(f"/readings/{kind}")
            self.assertEqual(res.status_code, 200, kind)
        res = self.client.get("/readings/nope")
        self.assertEqual(res.status_code, 404)

    def test_reviews_start_empty(self):
        res = self.client.get("/reviews")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"No reviews yet", res.data)

    def test_order_pendulum_3_with_word_doc_totals_22(self):
        self.login("client@starsstringsandcards.com", "client123")
        res = self.client.post(
            "/order/pendulum-3",
            data={"name": "Demo Client", "email": "client@starsstringsandcards.com",
                  "questions_text": "Will I find a new job soon?\nShould I move?\nIs this the right time?",
                  "word_doc": "yes"},
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        # $12 + $10 word doc = $22
        self.assertIn(b"$22", res.data)
        self.assertIn(b"Total: $22", res.data)

    def test_order_pendulum_1_with_2_extra_questions_totals_13(self):
        self.login("client@starsstringsandcards.com", "client123")
        res = self.client.post(
            "/order/pendulum-1",
            data={"name": "Demo Client", "email": "client@starsstringsandcards.com",
                  "questions_text": "Should I take the job?",
                  "extra_questions": "2"},
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        # $5 + 2 x $4 = $13
        self.assertIn(b"Total: $13", res.data)

    def test_order_astro_deep_is_60_no_double_word_doc(self):
        self.login("client@starsstringsandcards.com", "client123")
        res = self.client.post(
            "/order/astro-deep",
            data={"name": "Demo Client", "email": "client@starsstringsandcards.com",
                  "birth_date": "1990-05-14", "birth_time": "08:30",
                  "birth_place": "Eden, NC"},
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Total: $60", res.data)

    def test_five_new_astrology_packages_show_on_home_and_astrology_page(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        for name in (
            b"Compatibility Chart (Two People)",
            b"Year-Ahead Chart (Solar Return)",
            b"Love &amp; Relationships Chart",
            b"Career &amp; Life Purpose Chart",
            b"Saturn Return Chart",
        ):
            self.assertIn(name, res.data)
        res = self.client.get("/readings/astrology")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Compatibility Chart (Two People)", res.data)
        self.assertIn(b"$50", res.data)
        self.assertIn(b"$40", res.data)

    def test_order_each_new_astrology_package_totals(self):
        self.login("client@starsstringsandcards.com", "client123")
        base = {"name": "Demo Client", "email": "client@starsstringsandcards.com",
                "birth_date": "1990-05-14", "birth_time": "08:30",
                "birth_place": "Eden, NC"}
        partner = {"partner_name": "Alex Friend",
                   "partner_birth_date": "1992-03-02",
                   "partner_birth_time": "14:00",
                   "partner_birth_place": "Greensboro, NC"}
        cases = [
            ("astro-compat", 50, {**base, **partner}),
            ("astro-year", 45, dict(base)),
            ("astro-love", 40, dict(base)),
            ("astro-career", 40, dict(base)),
            ("astro-saturn", 45, dict(base)),
        ]
        for package_id, price, data in cases:
            res = self.client.post(f"/order/{package_id}", data=data,
                                   follow_redirects=True)
            self.assertEqual(res.status_code, 200, package_id)
            self.assertIn(f"Total: ${price}".encode(), res.data, package_id)

    def test_order_compat_saves_partner_and_admin_sees_it(self):
        self.login("client@starsstringsandcards.com", "client123")
        self.client.post(
            "/order/astro-compat",
            data={"name": "Demo Client", "email": "client@starsstringsandcards.com",
                  "birth_date": "1990-05-14", "birth_time": "08:30",
                  "birth_place": "Eden, NC",
                  "partner_name": "Alex Friend",
                  "partner_birth_date": "1992-03-02",
                  "partner_birth_time": "14:00",
                  "partner_birth_place": "Greensboro, NC"},
            follow_redirects=True,
        )
        self.login("admin@starsstringsandcards.com", "admin123")
        res = self.client.get("/admin")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Alex Friend", res.data)
        self.assertIn(b"1992-03-02", res.data)
        self.assertIn(b"Greensboro, NC", res.data)
        res = self.client.get("/admin/order/1/document")
        self.assertEqual(res.status_code, 200)
        self.assertIn("wordprocessingml", res.content_type)
        with ZipFile(__import__("io").BytesIO(res.data)) as z:
            xml = z.read("word/document.xml").decode("utf-8")
        self.assertIn("Alex Friend", xml)
        self.assertIn("1992-03-02", xml)
        self.assertIn("Greensboro, NC", xml)

    def test_order_compat_needs_partner_details(self):
        self.login("client@starsstringsandcards.com", "client123")
        res = self.client.post(
            "/order/astro-compat",
            data={"name": "Demo Client", "email": "client@starsstringsandcards.com",
                  "birth_date": "1990-05-14", "birth_time": "08:30",
                  "birth_place": "Eden, NC",
                  "partner_name": "", "partner_birth_date": "",
                  "partner_birth_place": ""},
            follow_redirects=True,
        )
        self.assertIn(b"other person", res.data)
        self.assertIn(b"birth date, and birth place", res.data)

    def test_order_astrology_needs_birth_date_and_place(self):
        self.login("client@starsstringsandcards.com", "client123")
        res = self.client.post(
            "/order/astro-chart",
            data={"name": "Demo Client", "email": "client@starsstringsandcards.com",
                  "birth_date": "", "birth_place": ""},
            follow_redirects=True,
        )
        self.assertIn(b"birth date and birth place", res.data)

    def test_pay_page_says_setup_in_progress_when_no_stripe_link(self):
        import config
        old_link = config.STRIPE_PAYMENT_LINK
        config.STRIPE_PAYMENT_LINK = ""
        try:
            self.login("client@starsstringsandcards.com", "client123")
            self.client.post(
                "/order/tarot-single",
                data={"name": "Demo Client", "email": "client@starsstringsandcards.com",
                      "questions_text": "What should I focus on this month?"},
                follow_redirects=True,
            )
            res = self.client.get("/pay/1")
            self.assertEqual(res.status_code, 200)
            self.assertIn(b"Payment setup is in progress", res.data)
            self.assertIn(b"Total: $10", res.data)
        finally:
            config.STRIPE_PAYMENT_LINK = old_link

    def test_pay_page_shows_stripe_button_and_exact_total_when_link_set(self):
        import config
        self.assertTrue(config.STRIPE_PAYMENT_LINK.startswith("https://buy.stripe.com/"))
        self.login("client@starsstringsandcards.com", "client123")
        self.client.post(
            "/order/tarot-single",
            data={"name": "Demo Client", "email": "client@starsstringsandcards.com",
                  "questions_text": "What should I focus on this month?"},
            follow_redirects=True,
        )
        res = self.client.get("/pay/1")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Pay now through Stripe", res.data)
        self.assertIn(b"qr-pay.png", res.data)
        self.assertIn(b"type your exact total", res.data)
        self.assertIn(config.STRIPE_PAYMENT_LINK.encode(), res.data)
        self.assertIn(b"Total: $10", res.data)

    def test_order_requires_login(self):
        res = self.client.get("/order/tarot-single", follow_redirects=True)
        self.assertIn(b"Log in", res.data)

    def test_review_saved_but_hidden_until_approved(self):
        res = self.client.post(
            "/reviews",
            data={"name": "Happy Client", "stars": "5",
                  "words": "My reading was spot on, thank you!"},
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        page = self.client.get("/reviews")
        self.assertNotIn(b"My reading was spot on", page.data)
        # Admin approves it, then it shows.
        self.login("admin@starsstringsandcards.com", "admin123")
        res = self.client.post("/admin/review/1/approve",
                               follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        page = self.client.get("/reviews")
        self.assertIn(b"My reading was spot on", page.data)

    def test_admin_marks_order_complete_and_downloads_word_doc(self):
        self.login("client@starsstringsandcards.com", "client123")
        self.client.post(
            "/order/tarot-3",
            data={"name": "Demo Client", "email": "client@starsstringsandcards.com",
                  "questions_text": "What does my year look like?"},
            follow_redirects=True,
        )
        self.login("admin@starsstringsandcards.com", "admin123")
        res = self.client.post("/admin/order/1/status",
                               data={"status": "complete"},
                               follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"complete", res.data)
        res = self.client.get("/admin/order/1/document")
        self.assertEqual(res.status_code, 200)
        self.assertIn("wordprocessingml", res.content_type)
        with ZipFile(__import__("io").BytesIO(res.data)) as z:
            xml = z.read("word/document.xml").decode("utf-8")
        self.assertIn("Demo Client", xml)
        self.assertIn("What does my year look like?", xml)

    def test_client_cannot_open_admin(self):
        self.login("client@starsstringsandcards.com", "client123")
        res = self.client.get("/admin", follow_redirects=True)
        self.assertIn(b"Log in", res.data)

    def test_register_and_my_orders(self):
        res = self.client.post(
            "/register",
            data={"name": "New Person", "email": "new@person.com",
                  "password": "newpass123"},
            follow_redirects=True,
        )
        self.assertIn(b"Log in", res.data)
        self.login("new@person.com", "newpass123")
        res = self.client.get("/my-orders")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"You have no orders yet", res.data)

    def test_robots_txt_allows_all_and_points_to_sitemap(self):
        res = self.client.get("/robots.txt")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"User-agent: *", res.data)
        self.assertIn(b"Allow: /", res.data)
        self.assertIn(b"Sitemap: http://localhost/sitemap.xml", res.data)

    def test_sitemap_lists_all_public_pages(self):
        res = self.client.get("/sitemap.xml")
        self.assertEqual(res.status_code, 200)
        for path in (b"http://localhost/</loc>",
                     b"http://localhost/readings/christmas</loc>",
                     b"http://localhost/readings/pendulum</loc>",
                     b"http://localhost/readings/tarot</loc>",
                     b"http://localhost/readings/astrology</loc>",
                     b"http://localhost/reviews</loc>",
                     b"http://localhost/register</loc>",
                     b"http://localhost/login</loc>"):
            self.assertIn(path, res.data)
        # home + 4 reading kinds + reviews + register + log in
        self.assertEqual(res.data.count(b"<url>"), 8)

    def test_email_case_insensitive_and_duplicate_blocked(self):
        self.client.post("/register", data={"name": "Case", "email": "Case@Person.COM", "password": "newpass123"}, follow_redirects=True)
        res = self.client.post("/register", data={"name": "Case2", "email": "case@person.com", "password": "otherpass"}, follow_redirects=True)
        self.assertIn(b"already signed up", res.data)
        res = self.login("CASE@person.com", "newpass123")
        self.assertIn(b"Hi, Case", res.data)

    def test_bad_email_and_short_password_rejected(self):
        res = self.client.post("/register", data={"name": "X", "email": "not-an-email", "password": "newpass123"}, follow_redirects=True)
        self.assertIn(b"real email", res.data)
        res = self.client.post("/register", data={"name": "X", "email": "x@person.com", "password": "123"}, follow_redirects=True)
        self.assertIn(b"at least 6", res.data)

    def test_order_ownership_and_admin_only(self):
        self.login("client@starsstringsandcards.com", "client123")
        self.client.post("/order/tarot-single", data={"name": "Demo", "email": "client@starsstringsandcards.com", "questions_text": "Q?"}, follow_redirects=True)
        self.client.post("/register", data={"name": "Other", "email": "other@person.com", "password": "newpass123"})
        self.login("other@person.com", "newpass123")
        self.assertEqual(self.client.get("/pay/1").status_code, 403)
        self.assertNotIn(b"Tarot", self.client.get("/my-orders").data.split(b"My orders")[1])
        for url in ("/admin/order/1/document",):
            self.assertIn(b"Log in", self.client.get(url, follow_redirects=True).data)
        res = self.client.post("/admin/order/1/status", data={"status": "paid"}, follow_redirects=True)
        self.assertIn(b"Log in", res.data)

    def test_forged_extras_ignored_and_over_200_blocked(self):
        self.login("client@starsstringsandcards.com", "client123")
        res = self.client.post("/order/tarot-single", data={"name": "D", "email": "client@starsstringsandcards.com", "questions_text": "Q?", "extra_questions": "9"}, follow_redirects=True)
        self.assertIn(b"Total: $10", res.data); self.assertNotIn(b"Extra questions:", res.data)
        res = self.client.post("/order/astro-deep", data={"name": "D", "email": "client@starsstringsandcards.com", "birth_date": "1990-05-14", "birth_place": "Eden, NC", "word_doc": "yes"}, follow_redirects=True)
        self.assertIn(b"Total: $60", res.data); self.assertNotIn(b"Detailed Word document: $10", res.data)
        res = self.client.post("/order/pendulum-5", data={"name": "D", "email": "client@starsstringsandcards.com", "questions_text": "Q?", "extra_questions": "100"}, follow_redirects=True)
        self.assertIn(b"over $200", res.data)

    def test_missing_things_404_and_favicon(self):
        self.login("admin@starsstringsandcards.com", "admin123")
        self.assertEqual(self.client.get("/pay/999").status_code, 404)
        self.assertEqual(self.client.get("/order/nope").status_code, 404)
        self.assertEqual(self.client.post("/admin/order/999/status", data={"status": "paid"}).status_code, 404)
        self.assertEqual(self.client.post("/admin/review/999/approve").status_code, 404)
        self.assertEqual(self.client.get("/admin/order/999/document").status_code, 404)
        self.assertEqual(self.client.get("/favicon.ico").status_code, 302)

    def test_facebook_share_photo_meta(self):
        html = self.client.get("/").data
        self.assertIn(b'property="og:image" content="https://stars-strings-and-cards.onrender.com/static/images/og-share.jpg"', html)
        self.assertIn(b'property="og:image:width" content="1200"', html)
        self.assertIn(b'property="og:image:height" content="630"', html)
        self.assertIn(b'name="twitter:card" content="summary_large_image"', html)
        img = self.client.get("/static/images/og-share.jpg")
        self.assertEqual(img.status_code, 200)
        self.assertEqual(img.mimetype, "image/jpeg")

    def test_christmas_bundles_pages_totals_and_validation(self):
        for path in ("/", "/readings/christmas"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, path)
            for text in (b"Christmas Bundles", b"Stocking Stuffer", b"$19",
                         b"Regular price $22", b"Christmas Cards", b"$38",
                         b"Regular price $43", b"New Year Stars", b"$69",
                         b"Regular price $82"):
                self.assertIn(text, res.data, (path, text))
        home = self.client.get("/").data
        self.assertLess(home.index(b"Christmas Bundles"), home.index(b"Pendulum Readings"))
        self.login("client@starsstringsandcards.com", "client123")
        base = {"name": "Demo Client", "email": "client@starsstringsandcards.com",
                "questions_text": "Pendulum questions and tarot question?"}
        for package_id, price in (("christmas-stocking-stuffer", 19),
                                  ("christmas-cards", 38)):
            res = self.client.post(f"/order/{package_id}", data=base, follow_redirects=True)
            self.assertIn(f"Total: ${price}".encode(), res.data, package_id)
        # New Year Stars needs birth details as well as questions.
        res = self.client.post("/order/christmas-new-year-stars", data=base, follow_redirects=True)
        self.assertIn(b"birth date and birth place", res.data)
        res = self.client.post("/order/christmas-new-year-stars",
            data={**base, "questions_text": "", "birth_date": "1990-05-14",
                  "birth_time": "08:30", "birth_place": "Eden, NC"},
            follow_redirects=True)
        self.assertIn(b"Please write your question", res.data)
        form = self.client.get("/order/christmas-new-year-stars").data
        for field in (b'name="birth_date"', b'name="birth_time"',
                      b'name="birth_place"', b'name="questions_text"'):
            self.assertIn(field, form)
        res = self.client.post("/order/christmas-new-year-stars",
            data={**base, "birth_date": "1990-05-14", "birth_time": "08:30",
                  "birth_place": "Eden, NC"}, follow_redirects=True)
        self.assertIn(b"Total: $69", res.data)

    def test_init_db_never_wipes_data(self):
        self.client.post("/reviews", data={"name": "Keep", "stars": "5", "words": "Keep me"}, follow_redirects=True)
        with app.app_context():
            init_db(); init_db()
        self.login("admin@starsstringsandcards.com", "admin123")
        self.assertIn(b"Keep me", self.client.get("/admin").data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
