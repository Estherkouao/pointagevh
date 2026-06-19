from django.db import migrations


def forwards(apps, schema_editor):
    # Placeholder migration to support future schema/data adjustments.
    # No data changes required for the current feature.
    pass


def backwards(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("pointagevh", "0008_alter_userprofile_role"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]

