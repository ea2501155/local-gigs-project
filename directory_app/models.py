import uuid

from django.core.validators import MinValueValidator
from django.db import models


class Genre(models.Model):
    genre_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    genre_name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=500, null=True, blank=True)
    country = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        db_table = "genres"

    def __str__(self):
        return self.genre_name


class User(models.Model):
    user_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(max_length=100, unique=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50, null=True, blank=True)
    password_hash = models.CharField(max_length=255)
    profile_image = models.CharField(max_length=255, unique=True, null=True, blank=True)
    about = models.CharField(max_length=500, null=True, blank=True)
    birth_date = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "users"
        verbose_name = "directory user"

    def __str__(self):
        return " ".join(filter(None, [self.first_name, self.last_name]))


class Venue(models.Model):
    venue_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    address = models.CharField(max_length=200)
    name = models.CharField(max_length=100, unique=True)
    capacity = models.IntegerField()
    promoter = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="promoted_venues"
    )

    class Meta:
        db_table = "venues"

    def __str__(self):
        return self.name


class Band(models.Model):
    band_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    manager = models.ForeignKey(User, on_delete=models.RESTRICT, related_name="managed_bands")
    genre = models.ForeignKey(
        Genre, db_column="genre", on_delete=models.SET_NULL,
        related_name="bands", null=True, blank=True,
    )
    description = models.CharField(max_length=500, null=True, blank=True)
    date_created = models.DateField()

    class Meta:
        db_table = "bands"

    def __str__(self):
        return self.name


class Gig(models.Model):
    gig_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    venue = models.ForeignKey(Venue, on_delete=models.RESTRICT, related_name="gigs")
    date = models.DateField()
    name = models.CharField(max_length=100)
    genre = models.ForeignKey(
        Genre, db_column="genre", on_delete=models.SET_NULL,
        related_name="gigs", null=True, blank=True,
    )
    status = models.CharField(max_length=20)
    price = models.DecimalField(
        "Ticket price (EGP)", max_digits=10, decimal_places=2,
        null=True, blank=True, validators=[MinValueValidator(0)],
    )

    class Meta:
        db_table = "gigs"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__isnull=True) | models.Q(price__gte=0),
                name="gigs_price_nonnegative",
            )
        ]

    def __str__(self):
        return self.name


class Playing(models.Model):
    pk = models.CompositePrimaryKey("gig_id", "band_id")
    gig = models.ForeignKey(Gig, on_delete=models.CASCADE, related_name="playings")
    band = models.ForeignKey(Band, on_delete=models.CASCADE, related_name="playings")
    role = models.CharField(max_length=50, null=True, blank=True)
    slot_order = models.IntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, null=True, blank=True)

    class Meta:
        db_table = "playings"

    def __str__(self):
        return f"{self.band} at {self.gig}"


class BookingRequest(models.Model):
    band_name = models.CharField(max_length=100)
    genre = models.ForeignKey(
        Genre, on_delete=models.PROTECT, null=True, blank=True,
        related_name="booking_requests", help_text="Leave blank for Other.",
    )
    venue = models.ForeignKey(Venue, on_delete=models.PROTECT, related_name="booking_requests")
    preferred_date = models.DateField()
    contact_email = models.EmailField()
    message = models.TextField(blank=True)

    class Meta:
        db_table = "booking_requests"

    def __str__(self):
        return f"{self.band_name} at {self.venue} on {self.preferred_date}"
