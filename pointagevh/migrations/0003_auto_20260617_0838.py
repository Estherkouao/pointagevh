from django.db import migrations


def create_default_users_and_groups(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    Group = apps.get_model('auth', 'Group')

    UserProfile = apps.get_model('pointagevh', 'UserProfile')

    # Création des groupes
    admin_group, _ = Group.objects.get_or_create(name='admin')
    Group.objects.get_or_create(name='responsable_department')
    Group.objects.get_or_create(name='ecodim')

    # Création du super administrateur
    admin_user = User.objects.filter(username='admin').first()

    if not admin_user:
        admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='Admin123456'
        )

    # Ajout au groupe admin
    admin_user.groups.add(admin_group)

    # Création du profil avec rôle ADMIN
    UserProfile.objects.get_or_create(
        user=admin_user,
        defaults={
            'role': 'ADMIN'
        }
    )


class Migration(migrations.Migration):

    dependencies = [
        ('pointagevh', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_default_users_and_groups),
    ]