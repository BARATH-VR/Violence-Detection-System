from rest_framework import serializers
from .models import datas

class datas_serializer(serializers.ModelSerializer):
    class Meta:
        model = datas
        fields = '__all__'