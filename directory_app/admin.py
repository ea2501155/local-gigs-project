from django.contrib import admin
from django.contrib.auth.hashers import make_password

from .models import Band, BookingRequest, Genre, Gig, User, Venue


@admin.register(User)
class DirectoryUserAdmin(admin.ModelAdmin):
    exclude = ("password_hash",)

    def save_model(self, request, obj, form, change):
        if not change:
            obj.password_hash = make_password(None)
        super().save_model(request, obj, form, change)


@admin.register(BookingRequest)
class BookingRequestAdmin(admin.ModelAdmin):
    list_display = ("band_name", "venue", "preferred_date", "contact_email")
    list_select_related = ("venue",)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "genre":
            kwargs["empty_label"] = "Other"
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


# Playing uses a composite primary key, which Django admin cannot register.
admin.site.register([Genre, Venue, Band, Gig])
