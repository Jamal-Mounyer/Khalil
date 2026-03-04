from rest_framework import serializers
from .models import CustomUser

class RegisterNormalUserSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = CustomUser
        fields = ('email', 'username', 'password', 'first_name', 
                  'mid_name', 'last_name', 'gender', 'dob', 'phone_number')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        instance = self.Meta.model(**validated_data)
        
        if password is not None:
            instance.set_password(password)
        
        instance.role = 'nu'
        instance.save()

        return instance 