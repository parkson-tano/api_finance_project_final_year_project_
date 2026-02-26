# transactions/serializers.py
from rest_framework import serializers
from .models import Transaction
from categories.serializers import CategorySerializer


class TransactionSerializer(serializers.ModelSerializer):
    category_details = CategorySerializer(source='category', read_only=True)

    class Meta:
        model = Transaction
        fields = ('id', 'type', 'amount', 'description', 'merchant', 'notes',
                  'date', 'category', 'category_details', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0")
        return value

    def validate(self, data):
        # Ensure category type matches transaction type
        if data.get('category'):
            if data['category'].type != data.get('type', self.instance.type if self.instance else None):
                raise serializers.ValidationError(
                    {"category": "Category type must match transaction type"}
                )
        return data
