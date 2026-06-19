from django.db import models
from django.contrib.auth.models import User


class Department(models.Model):

    name = models.CharField(
        max_length=150,
        unique=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.name


class Tribe(models.Model):

    name = models.CharField(
        max_length=150,
        unique=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.name


class UserProfile(models.Model):

    ROLE_ADMIN = "ADMIN"
    ROLE_RESPONSABLE = "RESP"
    ROLE_ECODIM = "ECODIM"

    ROLE_RESPONSABLE_TRIBE = "RESP_TRIBE"

    ROLE_CHOICES = [
        (ROLE_ADMIN, "Administrateur"),
        (ROLE_RESPONSABLE, "Responsable département"),
        (ROLE_RESPONSABLE_TRIBE, "Responsable tribu"),
        (ROLE_ECODIM, "Écodim"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_RESPONSABLE
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.user.username} - {self.role}"


class Member(models.Model):

    SEX_MALE = "M"
    SEX_FEMALE = "F"

    SEX_CHOICES = [
        (SEX_MALE, "Homme"),
        (SEX_FEMALE, "Femme"),
    ]

    # Optionnel : quand un "utilisateur Django" représente un membre pointable,
    # on relie son compte au membre.
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="member"
    )

    full_name = models.CharField(max_length=200)

    sex = models.CharField(
        max_length=1,
        choices=SEX_CHOICES
    )

    photo = models.ImageField(
        upload_to="member_photos/",
        null=True,
        blank=True,
    )

    phone = models.CharField(
        max_length=20,
        blank=True
    )

    external_id = models.CharField(
        max_length=120,
        blank=True,
        null=True,
        unique=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.full_name



class MemberDepartment(models.Model):

    member = models.ForeignKey(
        Member,
        on_delete=models.CASCADE
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE
    )

    class Meta:
        unique_together = (
            "member",
            "department"
        )

    def __str__(self):
        return f"{self.member} - {self.department}"


class MemberTribe(models.Model):

    member = models.ForeignKey(
        Member,
        on_delete=models.CASCADE
    )

    tribe = models.ForeignKey(
        Tribe,
        on_delete=models.CASCADE
    )

    class Meta:
        unique_together = (
            "member",
            "tribe"
        )

    def __str__(self):
        return f"{self.member} - {self.tribe}"


class Activity(models.Model):

    name = models.CharField(
        max_length=200,
        unique=True
    )

    starts_at = models.DateTimeField()

    def __str__(self):
        return self.name


class AttendanceSession(models.Model):

    activity = models.ForeignKey(
        Activity,
        on_delete=models.CASCADE
    )

    label = models.CharField(
        max_length=200,
        blank=True
    )

    is_open = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.label or self.activity.name


class UserDepartment(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE
    )

    class Meta:
        unique_together = (
            "user",
            "department"
        )


class UserTribe(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    tribe = models.ForeignKey(
        Tribe,
        on_delete=models.CASCADE
    )

    class Meta:
        unique_together = (
            "user",
            "tribe"
        )


class Presence(models.Model):

    attendance_session = models.ForeignKey(
        AttendanceSession,
        on_delete=models.CASCADE
    )

    member = models.ForeignKey(
        Member,
        on_delete=models.CASCADE
    )

    service_1 = models.BooleanField(
        default=False
    )

    service_2 = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "attendance_session",
                    "member"
                ],
                name="unique_presence_member_session"
            )
        ]

    def __str__(self):
        return f"{self.member} - {self.attendance_session}"
