from django import forms

from .models import Band, BookingRequest, Genre, Gig, Playing, Venue


def style_fields(form):
    for field in form.fields.values():
        widget = field.widget
        widget.attrs["class"] = "form-select" if isinstance(widget, forms.Select) else "form-control"


class GigForm(forms.ModelForm):
    status = forms.ChoiceField(
        choices=[(value, value) for value in ("Scheduled", "Sold Out", "Postponed", "Cancelled", "Completed")],
        initial="Scheduled",
    )

    class Meta:
        model = Gig
        fields = ["name", "date", "venue", "genre", "price", "status"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "price": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["venue"].queryset = Venue.objects.order_by("name")
        self.fields["genre"].queryset = Genre.objects.order_by("genre_name")
        style_fields(self)


class LineupForm(forms.Form):
    original_band = forms.UUIDField(required=False, widget=forms.HiddenInput)
    band = forms.ModelChoiceField(
        queryset=Band.objects.order_by("name"), widget=forms.Select(attrs={"class": "form-select"}),
    )
    role = forms.CharField(
        max_length=50, required=False, empty_value=None,
        widget=forms.TextInput(attrs={"class": "form-control", "list": "lineup-roles"}),
    )
    slot_order = forms.IntegerField(
        required=False, min_value=-2147483648, max_value=2147483647,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )


class BaseLineupFormSet(forms.BaseFormSet):
    deletion_widget = forms.CheckboxInput(attrs={"class": "form-check-input"})

    def __init__(self, *args, playings, **kwargs):
        self.playings = {slot.band_id: slot for slot in playings}
        initial = [
            {"original_band": slot.band_id, "band": slot.band_id, "role": slot.role,
             "slot_order": slot.slot_order}
            for slot in self.playings.values()
        ]
        super().__init__(*args, prefix="lineup", initial=initial, **kwargs)

    def clean(self):
        super().clean()
        if not self.management_form.is_valid():
            return
        original_bands = [form.cleaned_data.get("original_band") for form in self.initial_forms]
        if (
            self.initial_form_count() != len(self.playings)
            or self.total_form_count() < len(self.playings)
            or original_bands != list(self.playings)
        ):
            raise forms.ValidationError("The lineup has changed. Reload the gig before editing it.")

        selected = set()
        for form in self.forms:
            data = form.cleaned_data
            band = data.get("band")
            if not band or data.get("DELETE"):
                continue
            if band.pk in selected:
                raise forms.ValidationError("Each band can appear only once in this lineup.")
            selected.add(band.pk)

    def save(self, gig):
        retained = set()
        for data in self.cleaned_data:
            if not data or data.get("DELETE"):
                continue
            band_id = data["band"].pk
            retained.add(band_id)
            slot = self.playings.get(band_id)
            if slot is None:
                Playing.objects.create(gig=gig, band_id=band_id, role=data["role"],
                                       slot_order=data["slot_order"], status="Confirmed")
            elif (slot.role, slot.slot_order) != (data["role"], data["slot_order"]):
                slot.role = data["role"]
                slot.slot_order = data["slot_order"]
                slot.save(update_fields=["role", "slot_order"])
        removed = self.playings.keys() - retained
        if removed:
            gig.playings.filter(band_id__in=removed).delete()


LineupFormSet = forms.formset_factory(LineupForm, formset=BaseLineupFormSet, extra=1, can_delete=True)


class BookingRequestForm(forms.ModelForm):
    genre = forms.ChoiceField(label="Music genre")

    class Meta:
        model = BookingRequest
        fields = ["band_name", "genre", "venue", "preferred_date", "contact_email", "message"]
        labels = {"message": "Message (optional)"}
        widgets = {
            "preferred_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "message": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.genres = {str(genre.pk): genre for genre in Genre.objects.order_by("genre_name")}
        choices = [("", "Choose a genre")]
        choices.extend((key, genre.genre_name) for key, genre in self.genres.items())
        choices.append(("other", "Other"))
        self.fields["genre"].choices = choices
        self.fields["venue"].queryset = Venue.objects.order_by("name")
        self.fields["venue"].empty_label = "Choose a venue"
        style_fields(self)

    def clean_genre(self):
        value = self.cleaned_data["genre"]
        return None if value == "other" else self.genres[value]
