# budgets/models.py
from datetime import timedelta

from django.db import models
from django.core.validators import MinValueValidator
from users.models import User
from categories.models import Category


class Budget(models.Model):
    PERIOD_CHOICES = [
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
    ]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='budgets')
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name='budgets', null=True, blank=True)
    name = models.CharField(max_length=100)
    amount = models.DecimalField(
        max_digits=12, decimal_places=0, validators=[MinValueValidator(0)])
    period = models.CharField(
        max_length=10, choices=PERIOD_CHOICES, default='monthly')
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    alert_threshold = models.IntegerField(
        default=80, help_text="Alert when percentage used reaches this value")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'budgets'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_active']),
        ]

    def __str__(self):
        return f"{self.name} - {self.amount}"

    @property
    def spent_amount(self):
        from transactions.models import Transaction
        from django.db.models import Sum
        from django.utils import timezone

        filters = {
            'user': self.user,
            'type': 'expense',
        }

        if self.category:
            filters['category'] = self.category

        # Date range based on period
        today = timezone.now().date()

        if self.period == 'monthly':
            filters['date__year'] = today.year
            filters['date__month'] = today.month
        elif self.period == 'weekly':
            start_of_week = today - timedelta(days=today.weekday())
            filters['date__gte'] = start_of_week
            filters['date__lte'] = start_of_week + timedelta(days=6)
        elif self.period == 'yearly':
            filters['date__year'] = today.year

        # Custom date range if specified
        if self.start_date and not self.period:
            filters['date__gte'] = self.start_date
        if self.end_date:
            filters['date__lte'] = self.end_date

        spent = Transaction.objects.filter(
            **filters).aggregate(total=Sum('amount'))['total'] or 0
        return spent

    @property
    def percentage_used(self):
        if self.amount > 0:
            return (self.spent_amount / self.amount) * 100
        return 0

    @property
    def remaining(self):
        return self.amount - self.spent_amount

    @property
    def status(self):
        percentage = self.percentage_used
        if percentage >= 100:
            return 'exceeded'
        elif percentage >= self.alert_threshold:
            return 'warning'
        else:
            return 'good'
