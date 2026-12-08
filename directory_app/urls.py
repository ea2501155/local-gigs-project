from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("gigs/", views.gig_list, name="gig_list"),
    path("gigs/add/", views.gig_form, name="gig_add"),
    path("gigs/<uuid:pk>/edit/", views.gig_form, name="gig_edit"),
    path("gigs/<uuid:pk>/delete/", views.gig_delete, name="gig_delete"),
    path("venues/", views.venue_list, name="venue_list"),
    path("booking/", views.booking_request, name="booking_request"),
]
