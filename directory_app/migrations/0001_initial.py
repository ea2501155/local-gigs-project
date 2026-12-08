import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Genre',
            fields=[
                ('genre_id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('genre_name', models.CharField(max_length=50, unique=True)),
                ('description', models.CharField(blank=True, max_length=500, null=True)),
                ('country', models.CharField(blank=True, max_length=50, null=True)),
            ],
            options={
                'db_table': 'genres',
            },
        ),
        migrations.CreateModel(
            name='User',
            fields=[
                ('user_id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('email', models.EmailField(max_length=100, unique=True)),
                ('first_name', models.CharField(max_length=50)),
                ('last_name', models.CharField(blank=True, max_length=50, null=True)),
                ('password_hash', models.CharField(max_length=255)),
                ('profile_image', models.CharField(blank=True, max_length=255, null=True, unique=True)),
                ('about', models.CharField(blank=True, max_length=500, null=True)),
                ('birth_date', models.DateField(blank=True, null=True)),
            ],
            options={
                'verbose_name': 'directory user',
                'db_table': 'users',
            },
        ),
        migrations.CreateModel(
            name='Band',
            fields=[
                ('band_id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=100, unique=True)),
                ('description', models.CharField(blank=True, max_length=500, null=True)),
                ('date_created', models.DateField()),
                ('genre', models.ForeignKey(blank=True, db_column='genre', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='bands', to='directory_app.genre')),
                ('manager', models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='managed_bands', to='directory_app.user')),
            ],
            options={
                'db_table': 'bands',
            },
        ),
        migrations.CreateModel(
            name='Gig',
            fields=[
                ('gig_id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('date', models.DateField()),
                ('name', models.CharField(max_length=100)),
                ('status', models.CharField(max_length=20)),
                ('genre', models.ForeignKey(blank=True, db_column='genre', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='gigs', to='directory_app.genre')),
            ],
            options={
                'db_table': 'gigs',
            },
        ),
        migrations.CreateModel(
            name='Playing',
            fields=[
                ('pk', models.CompositePrimaryKey('gig_id', 'band_id', blank=True, editable=False, primary_key=True, serialize=False)),
                ('role', models.CharField(blank=True, max_length=50, null=True)),
                ('slot_order', models.IntegerField(blank=True, null=True)),
                ('status', models.CharField(blank=True, max_length=20, null=True)),
                ('band', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='playings', to='directory_app.band')),
                ('gig', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='playings', to='directory_app.gig')),
            ],
            options={
                'db_table': 'playings',
            },
        ),
        migrations.CreateModel(
            name='Venue',
            fields=[
                ('venue_id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('address', models.CharField(max_length=200)),
                ('name', models.CharField(max_length=100, unique=True)),
                ('capacity', models.IntegerField()),
                ('promoter', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='promoted_venues', to='directory_app.user')),
            ],
            options={
                'db_table': 'venues',
            },
        ),
        migrations.AddField(
            model_name='gig',
            name='venue',
            field=models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='gigs', to='directory_app.venue'),
        ),
        migrations.CreateModel(
            name='BookingRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('band_name', models.CharField(max_length=100)),
                ('preferred_date', models.DateField()),
                ('contact_email', models.EmailField(max_length=254)),
                ('message', models.TextField(blank=True)),
                ('genre', models.ForeignKey(blank=True, help_text='Leave blank for Other.', null=True, on_delete=django.db.models.deletion.PROTECT, related_name='booking_requests', to='directory_app.genre')),
                ('venue', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='booking_requests', to='directory_app.venue')),
            ],
            options={
                'db_table': 'booking_requests',
            },
        ),
    ]
