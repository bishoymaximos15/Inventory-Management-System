from django.contrib.auth.models import User
from django.db import models


class UserProfile(models.Model):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Administrator'
        MANAGER = 'MANAGER', 'Warehouse manager'
        CLERK = 'CLERK', 'Stock clerk'
        BUYER = 'BUYER', 'Buyer'
        VIEWER = 'VIEWER', 'Read only'

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.CLERK)
    display_name = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=40, blank=True)

    def __str__(self):
        return self.display_name or self.user.get_username()

    @property
    def label(self):
        return self.display_name or self.user.get_full_name() or self.user.username
