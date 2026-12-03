from .models import *
from rest_framework import serializers

class AIChatSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = AIChat
        fields = ('__all__')

class AIPromptSerializer(serializers.ModelSerializer):

    class Meta:
        model = Prompt
        fields = ('__all__')