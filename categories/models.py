# categories/models.py
from django.db import models
from users.models import User


class Category(models.Model):
    TYPE_CHOICES = [
        ('income', 'Income'),
        ('expense', 'Expense'),
    ]

    COLOR_CHOICES = [
        ('blue', 'Blue'), ('green', 'Green'), ('red', 'Red'),
        ('yellow', 'Yellow'), ('purple', 'Purple'), ('pink', 'Pink'),
        ('indigo', 'Indigo'), ('orange', 'Orange'), ('amber', 'Amber'),
        ('gray', 'Gray'), ('emerald', 'Emerald'), ('cyan', 'Cyan'),
    ]

    name = models.CharField(max_length=100)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    icon = models.CharField(max_length=50, default='💰')
    color = models.CharField(
        max_length=20, choices=COLOR_CHOICES, default='blue')
    user = models.ForeignKey(User, on_delete=models.CASCADE,
                             related_name='categories', null=True, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'categories'
        unique_together = ['name', 'user']
        ordering = ['name']

    def __str__(self):
        return self.name

    @classmethod
    def get_default_categories(cls):
        return [
            # Income
            {'name': 'Salary', 'type': 'income', 'icon': '💰',
                'color': 'green', 'is_default': True},
            {'name': 'Freelance', 'type': 'income', 'icon': '💻',
                'color': 'blue', 'is_default': True},
            {'name': 'Investment', 'type': 'income', 'icon': '📈',
                'color': 'purple', 'is_default': True},
            {'name': 'Business', 'type': 'income', 'icon': '🏢',
                'color': 'indigo', 'is_default': True},
            {'name': 'Gift', 'type': 'income', 'icon': '🎁',
                'color': 'pink', 'is_default': True},

            # Expenses
            {'name': 'Housing', 'type': 'expense', 'icon': '🏠',
                'color': 'blue', 'is_default': True},
            {'name': 'Groceries', 'type': 'expense', 'icon': '🛒',
                'color': 'green', 'is_default': True},
            {'name': 'Dining', 'type': 'expense', 'icon': '🍽️',
                'color': 'orange', 'is_default': True},
            {'name': 'Transportation', 'type': 'expense',
                'icon': '🚗', 'color': 'amber', 'is_default': True},
            {'name': 'Entertainment', 'type': 'expense',
                'icon': '🎬', 'color': 'purple', 'is_default': True},
            {'name': 'Utilities', 'type': 'expense', 'icon': '💡',
                'color': 'yellow', 'is_default': True},
            {'name': 'Shopping', 'type': 'expense', 'icon': '🛍️',
                'color': 'pink', 'is_default': True},
            {'name': 'Healthcare', 'type': 'expense',
                'icon': '🏥', 'color': 'red', 'is_default': True},
            {'name': 'Education', 'type': 'expense', 'icon': '📚',
                'color': 'indigo', 'is_default': True},
            {'name': 'Insurance', 'type': 'expense', 'icon': '🛡️',
                'color': 'cyan', 'is_default': True},
            {'name': 'Subscriptions', 'type': 'expense',
                'icon': '📱', 'color': 'emerald', 'is_default': True},
            {'name': 'Other', 'type': 'expense', 'icon': '📦',
                'color': 'gray', 'is_default': True},
        ]
