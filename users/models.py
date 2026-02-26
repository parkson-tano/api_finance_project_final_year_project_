# users/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

class User(AbstractUser):
    CURRENCY_CHOICES = [
        ('XAF', 'Central African CFA Franc'),
        ('USD', 'US Dollar'),
        ('EUR', 'Euro'),
        ('GBP', 'British Pound'),
    ]
    
    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('fr', 'French'),
    ]
    
    email = models.EmailField(_('email address'), unique=True)
    phone_number = models.CharField(max_length=20, blank=True)
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='XAF')
    language = models.CharField(max_length=2, choices=LANGUAGE_CHOICES, default='en')
    monthly_budget = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    savings_goal = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    
    # Notification preferences
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=True)
    sms_alerts = models.BooleanField(default=False)
    budget_alerts = models.BooleanField(default=True)
    weekly_report = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.email

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email

    @property
    def transaction_count(self):
        return self.transactions.count()

    @property
    def account_age_days(self):
        from django.utils import timezone
        return (timezone.now() - self.date_joined).days