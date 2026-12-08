from datetime import timedelta

from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Band, BookingRequest, Genre, Gig, Playing, User, Venue


class SoundwaveTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.date = timezone.localdate() + timedelta(days=7)
        cls.promoter = User.objects.create(
            email="promoter@example.test", first_name="Mona", last_name="Ali",
            password_hash="!",
        )
        cls.hall = Venue.objects.create(
            name="Tangent Hall", address="25 River Street", capacity=350,
            promoter=cls.promoter,
        )
        cls.club = Venue.objects.create(name="Beacon Club", address="9 Coast Road", capacity=80)
        cls.genre = Genre.objects.create(genre_name="Dream Pop")
        cls.other_genre = Genre.objects.create(genre_name="Bebop")
        cls.band = Band.objects.create(
            name="Landing Lights", manager=cls.promoter, genre=cls.genre,
            date_created=timezone.localdate(),
        )
        cls.show = Gig.objects.create(
            name="Solstice Sessions", date=cls.date, venue=cls.hall,
            genre=cls.genre, status="Scheduled",
        )
        Playing.objects.create(
            gig=cls.show, band=cls.band, role="Headliner", slot_order=1, status="Confirmed",
        )
        cls.other_show = Gig.objects.create(
            name="Brass at Dusk", date=cls.date, venue=cls.club,
            genre=cls.other_genre, status="Scheduled",
        )

    def test_home_lists_upcoming_scheduled_headliners(self):
        for name, date, status in [
            ("Last Season", timezone.localdate() - timedelta(days=1), "Scheduled"),
            ("Called Off", self.date, "Cancelled"),
        ]:
            gig = Gig.objects.create(
                name=name, date=date, venue=self.hall, genre=self.genre, status=status,
            )
            Playing.objects.create(gig=gig, band=self.band, role="Headliner", status="Confirmed")
        response = self.client.get(reverse("index"))
        self.assertContains(response, self.show.name)
        self.assertContains(response, self.band.name)
        self.assertNotContains(response, self.other_show.name)
        self.assertNotContains(response, "Last Season")
        self.assertNotContains(response, "Called Off")

    def test_feed_search_matches_band_genre_and_venue(self):
        for query in ("LANDING", "dream pop", "tangent"):
            with self.subTest(query=query):
                response = self.client.get(reverse("gig_list"), {"q": query})
                self.assertContains(response, self.show.name)
                self.assertNotContains(response, self.other_show.name)

    def test_feed_combines_genre_venue_and_inclusive_from_date(self):
        excluded = [
            ("At the Other Venue", self.club, self.genre, self.date),
            ("A Different Sound", self.hall, self.other_genre, self.date),
            ("One Day Early", self.hall, self.genre, self.date - timedelta(days=1)),
        ]
        for name, venue, genre, date in excluded:
            Gig.objects.create(name=name, date=date, venue=venue, genre=genre, status="Scheduled")
        response = self.client.get(reverse("gig_list"), {
            "genre": self.genre.genre_name, "venue": self.hall.name, "date": self.date.isoformat(),
        })
        self.assertContains(response, self.show.name)
        for name, *_ in excluded:
            self.assertNotContains(response, name)

    def test_venue_anchor_links_to_the_correct_lineup(self):
        anchor = f"venue-{self.hall.pk}"
        venues_url = reverse("venue_list")
        feed = self.client.get(reverse("gig_list"))
        self.assertContains(feed, f'href="{venues_url}#{anchor}"')
        response = self.client.get(venues_url)
        self.assertContains(response, f'id="{anchor}"')
        venue_card = response.text.split(f'id="{anchor}"', 1)[1].split("</article>", 1)[0]
        for detail in (self.hall.address, "Mona Ali", self.show.name, self.band.name):
            self.assertIn(detail, venue_card)
        self.assertNotIn(self.other_show.name, venue_card)

    def booking_data(self):
        return {
            "band_name": "Bright Patterns", "genre": str(self.genre.pk),
            "venue": str(self.hall.pk), "preferred_date": self.date.isoformat(),
            "contact_email": "band@example.test", "message": "We can play an acoustic set.",
        }

    def test_booking_persists_the_form_and_redirects(self):
        data = self.booking_data()
        url = reverse("booking_request")
        response = self.client.post(url, data)
        self.assertRedirects(response, url)
        booking = BookingRequest.objects.get()
        self.assertEqual(booking.band_name, data["band_name"])
        self.assertEqual(booking.genre, self.genre)
        self.assertEqual(booking.venue, self.hall)
        self.assertEqual(booking.preferred_date, self.date)
        self.assertEqual(booking.contact_email, data["contact_email"])
        self.assertEqual(booking.message, data["message"])

    def test_booking_accepts_other_genre_and_an_empty_message(self):
        data = {**self.booking_data(), "genre": "other", "message": ""}
        url = reverse("booking_request")
        self.assertRedirects(self.client.post(url, data), url)
        self.assertIsNone(BookingRequest.objects.get().genre)

    def test_booking_rejects_invalid_fields(self):
        for field, value in [
            ("band_name", " "), ("genre", "missing"), ("venue", "unknown"),
            ("preferred_date", "not-a-date"), ("contact_email", "missing-domain"),
        ]:
            with self.subTest(field=field):
                data = {**self.booking_data(), field: value}
                response = self.client.post(reverse("booking_request"), data)
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                self.assertFalse(BookingRequest.objects.exists())

    def test_booking_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        url = reverse("booking_request")
        self.assertContains(client.get(url), "csrfmiddlewaretoken")
        self.assertEqual(client.post(url, self.booking_data()).status_code, 403)
        self.assertFalse(BookingRequest.objects.exists())

    def test_booking_admin_requires_login(self):
        url = reverse("admin:directory_app_bookingrequest_changelist")
        self.assertRedirects(self.client.get(url), f'{reverse("admin:login")}?next={url}')


class StaffGigTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.contrib.auth import get_user_model

        accounts = get_user_model()
        cls.staff = accounts.objects.create_user("reviewer", is_staff=True)
        cls.member = accounts.objects.create_user("listener")
        cls.venue = Venue.objects.create(name="City Theatre", address="1 Main Road", capacity=200)
        cls.gig = Gig.objects.create(
            venue=cls.venue, name="Previous Show", date=timezone.localdate() - timedelta(days=1),
            status="Completed",
        )

    def gig_data(self, name):
        return {
            "name": name, "venue": str(self.venue.pk), "genre": "",
            "date": (timezone.localdate() + timedelta(days=7)).isoformat(), "status": "Scheduled",
        }

    def test_staff_can_create_edit_and_confirm_deletion(self):
        self.client.force_login(self.staff)
        feed = reverse("gig_list")
        add = reverse("gig_add")
        self.assertContains(self.client.get(feed), self.gig.name)
        self.assertContains(self.client.get(feed), add)
        self.assertContains(self.client.get(add), "csrfmiddlewaretoken")
        self.assertRedirects(self.client.post(add, self.gig_data("Opening Set")), feed)
        gig = Gig.objects.get(name="Opening Set")
        edit = reverse("gig_edit", args=[gig.pk])
        delete = reverse("gig_delete", args=[gig.pk])
        self.assertContains(self.client.get(feed), edit)
        self.assertContains(self.client.get(feed), delete)
        self.assertContains(self.client.get(edit), "Opening Set")
        self.assertRedirects(self.client.post(edit, self.gig_data("Evening Set")), feed)
        gig.refresh_from_db()
        self.assertEqual(gig.name, "Evening Set")
        self.assertContains(self.client.get(delete), "Evening Set")
        self.assertTrue(Gig.objects.filter(pk=gig.pk).exists())
        self.assertRedirects(self.client.post(delete), feed)
        self.assertFalse(Gig.objects.filter(pk=gig.pk).exists())
        self.assertEqual(self.client.get(edit).status_code, 404)

    def test_public_and_nonstaff_cannot_manage_gigs(self):
        initial_count = Gig.objects.count()
        add = reverse("gig_add")
        edit = reverse("gig_edit", args=[self.gig.pk])
        delete = reverse("gig_delete", args=[self.gig.pk])
        for account in (None, self.member):
            with self.subTest(account=account):
                if account:
                    self.client.force_login(account)
                public = self.client.get(reverse("gig_list"))
                self.assertNotContains(public, add)
                self.assertNotContains(public, self.gig.name)
                for url in (add, edit, delete):
                    self.assertIn(self.client.post(url, self.gig_data("Changed")).status_code, (302, 403))
                self.assertEqual(Gig.objects.count(), initial_count)
                self.gig.refresh_from_db()
                self.assertEqual(self.gig.name, "Previous Show")

    def test_staff_mutations_require_csrf_and_valid_fields(self):
        initial_count = Gig.objects.count()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        delete = reverse("gig_delete", args=[self.gig.pk])
        self.assertEqual(client.post(delete).status_code, 403)
        self.client.force_login(self.staff)
        invalid = {**self.gig_data(""), "date": "invalid"}
        response = self.client.post(reverse("gig_add"), invalid)
        self.assertEqual(response.status_code, 200)
        self.assertIn("date", response.context["form"].errors)
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Gig.objects.count(), initial_count)

    def test_optional_egp_price_in_staff_form_and_public_cards(self):
        self.client.force_login(self.staff)
        for name, price in [("Free Show", "0"), ("Paid Show", "150.50"), ("Unpriced Show", "")]:
            data = {**self.gig_data(name), "price": price}
            self.assertRedirects(self.client.post(reverse("gig_add"), data), reverse("gig_list"))
        invalid = {**self.gig_data("Invalid Show"), "price": "-0.01"}
        response = self.client.post(reverse("gig_add"), invalid)
        self.assertIn("price", response.context["form"].errors)
        self.assertFalse(Gig.objects.filter(name="Invalid Show").exists())
        self.client.logout()
        for name, price in [("Free Show", "0.00"), ("Paid Show", "150.50"), ("Unpriced Show", "")]:
            response = self.client.get(reverse("gig_list"), {"q": name})
            self.assertContains(response, name)
            if price:
                self.assertContains(response, f"EGP {price}")
            else:
                self.assertNotContains(response, "EGP")

    def test_lineups_are_saved_with_the_gig_and_show_in_public_pages(self):
        self.client.force_login(self.staff)
        manager = User.objects.create(email="manager@example.test", first_name="Sam", password_hash="!")
        bands = [
            Band.objects.create(name=name, manager=manager, date_created=timezone.localdate())
            for name in ("Early Set", "Closing Act")
        ]
        fields = {
            "lineup-TOTAL_FORMS": "2", "lineup-INITIAL_FORMS": "0",
            "lineup-0-band": str(bands[0].pk), "lineup-0-role": "Opening Act", "lineup-0-slot_order": "1",
            "lineup-1-band": str(bands[1].pk), "lineup-1-role": "Headliner", "lineup-1-slot_order": "2",
        }
        data = {**self.gig_data("City Sessions"), **fields}
        url = reverse("gig_add")
        self.assertContains(self.client.get(url), 'name="lineup-TOTAL_FORMS"')
        self.assertRedirects(self.client.post(url, data), reverse("gig_list"))
        gig = Gig.objects.get(name="City Sessions")
        self.assertEqual(list(gig.playings.order_by("slot_order").values_list("band__name", flat=True)),
                         ["Early Set", "Closing Act"])
        home = self.client.get(reverse("index"))
        self.assertContains(home, "City Sessions")
        self.assertContains(home, "Closing Act")

        edit = reverse("gig_edit", args=[gig.pk])
        gig.playings.filter(band=bands[1]).update(status="Performed")
        fields.update({
            "lineup-INITIAL_FORMS": "2", "lineup-0-original_band": str(bands[0].pk),
            "lineup-1-original_band": str(bands[1].pk), "lineup-0-DELETE": "on",
            "lineup-1-slot_order": "1",
        })
        self.assertRedirects(self.client.post(edit, {**self.gig_data("Final Set"), **fields}), reverse("gig_list"))
        remaining = gig.playings.get()
        self.assertEqual((remaining.band, remaining.slot_order, remaining.status), (bands[1], 1, "Performed"))

    def test_invalid_lineup_cannot_partially_create_gig(self):
        self.client.force_login(self.staff)
        manager = User.objects.create(email="another@example.test", first_name="Ari", password_hash="!")
        band = Band.objects.create(name="Echo", manager=manager, date_created=timezone.localdate())
        data = {**self.gig_data("Duplicate Band"), "lineup-TOTAL_FORMS": "2", "lineup-INITIAL_FORMS": "0"}
        for index in range(2):
            data.update({
                f"lineup-{index}-band": str(band.pk), f"lineup-{index}-role": "Opening Act",
                f"lineup-{index}-slot_order": str(index + 1),
            })
        self.assertEqual(self.client.post(reverse("gig_add"), data).status_code, 200)
        self.assertFalse(Gig.objects.filter(name="Duplicate Band").exists())
