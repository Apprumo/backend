from rest_framework import serializers


class SairSerializer(serializers.Serializer):
    refresh = serializers.CharField()
