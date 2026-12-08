import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('directory_app', '0002_postgresql_constraints'),
    ]

    operations = [
        migrations.AddField(
            model_name='gig',
            name='price',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, validators=[django.core.validators.MinValueValidator(0)], verbose_name='Ticket price (EGP)'),
        ),
        migrations.AddConstraint(
            model_name='gig',
            constraint=models.CheckConstraint(condition=models.Q(('price__isnull', True), ('price__gte', 0), _connector='OR'), name='gigs_price_nonnegative'),
        ),
    ]
