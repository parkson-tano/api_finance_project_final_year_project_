# categories/serializers.py
from rest_framework import serializers
from .models import Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'type', 'icon',
                  'color', 'is_default', 'created_at')
        read_only_fields = ('id', 'is_default', 'created_at')

    def validate(self, data):
        request = self.context.get('request')
        if request and request.method == 'POST':
            # Check if category with same name exists for this user
            user = request.user
            name = data.get('name')
            if name and Category.objects.filter(user=user, name__iexact=name).exists():
                raise serializers.ValidationError(
                    {'name': 'Category with this name already exists'})
        return data
