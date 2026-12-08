"""Retain the source schema's UUID defaults and delete actions for direct SQL writes."""

from django.db import migrations


UUID_COLUMNS = (
    ("genres", "genre_id"),
    ("users", "user_id"),
    ("venues", "venue_id"),
    ("bands", "band_id"),
    ("gigs", "gig_id"),
)

FOREIGN_KEYS = (
    ("venues", "promoter_id", "users", "user_id", "SET NULL"),
    ("bands", "manager_id", "users", "user_id", "RESTRICT"),
    ("bands", "genre", "genres", "genre_id", "SET NULL"),
    ("gigs", "venue_id", "venues", "venue_id", "RESTRICT"),
    ("gigs", "genre", "genres", "genre_id", "SET NULL"),
    ("playings", "gig_id", "gigs", "gig_id", "CASCADE"),
    ("playings", "band_id", "bands", "band_id", "CASCADE"),
)


def configure_postgresql(schema_editor, restore_django_defaults):
    connection = schema_editor.connection
    if connection.vendor != "postgresql":
        return

    quote = schema_editor.quote_name
    default = "DROP DEFAULT" if restore_django_defaults else "SET DEFAULT gen_random_uuid()"
    for table, column in UUID_COLUMNS:
        schema_editor.execute(f"ALTER TABLE {quote(table)} ALTER COLUMN {quote(column)} {default}")

    with connection.cursor() as cursor:
        for table, column, target, key, action in FOREIGN_KEYS:
            constraints = connection.introspection.get_constraints(cursor, table)
            constraint_name, = (
                name for name, info in constraints.items()
                if info["columns"] == [column] and info["foreign_key"] == (target, key)
            )
            clause = (
                "DEFERRABLE INITIALLY DEFERRED" if restore_django_defaults
                else f"ON DELETE {action}"
            )
            schema_editor.execute(
                f"ALTER TABLE {quote(table)} DROP CONSTRAINT {quote(constraint_name)}, "
                f"ADD CONSTRAINT {quote(constraint_name)} FOREIGN KEY ({quote(column)}) "
                f"REFERENCES {quote(target)} ({quote(key)}) {clause}"
            )


def apply_source_constraints(apps, schema_editor):
    configure_postgresql(schema_editor, restore_django_defaults=False)


def restore_django_constraints(apps, schema_editor):
    configure_postgresql(schema_editor, restore_django_defaults=True)


class Migration(migrations.Migration):
    dependencies = [("directory_app", "0001_initial")]

    operations = [migrations.RunPython(apply_source_constraints, restore_django_constraints)]
