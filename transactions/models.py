# transactions/models.py
from django.db import models
from django.db.models import Q
from django.core.validators import MinValueValidator
from users.models import User
from categories.models import Category


class Transaction(models.Model):
    TYPE_CHOICES = [
        ('income', 'Income'),
        ('expense', 'Expense'),
    ]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='transactions')
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, related_name='transactions')
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    amount = models.DecimalField(
        max_digits=12, decimal_places=0, validators=[MinValueValidator(0)])
    description = models.CharField(max_length=200)
    merchant = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'transactions'
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['user', 'date']),
            models.Index(fields=['user', 'type']),
            models.Index(fields=['user', 'category']),
        ]

    def __str__(self):
        return f"{self.description} - {self.amount}"

    def save(self, *args, **kwargs):
        # Auto-assign 'Other' category for uncategorized expenses
        if not self.category and self.type == 'expense':
            other = Category.objects.filter(
                Q(user=self.user) | Q(is_default=True),
                name='Other',
                type='expense'
            ).first()
            if other:
                self.category = other
        super().save(*args, **kwargs)
