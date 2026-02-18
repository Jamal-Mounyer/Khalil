from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager

# Create your models here.
class CustomUserManager(BaseUserManager):
    def create_user(self,email, username, password, role, first_name, 
                    mid_name, last_name, gender, dob, phone_number, **other_fields):
        
        if not email:
            raise ValueError('You must provide an email address')
                

        user = self.model(
            email = self.normalize_email(email),
            username = username,
            role = role, 
            first_name = first_name,
            mid_name = mid_name,
            last_name = last_name,
            gender = gender,
            dob = dob, 
            phone_number = phone_number,
            **other_fields 
        )
        print(password)
        user.set_password(password)
        user.save(using = self._db)
        print(user.password)
        return user

    def create_superuser(self, email, username, password, role, first_name, 
                    mid_name, last_name, gender, dob, phone_number, **other_fields):
        

        other_fields.setdefault('is_staff', True)

        if not email:
            raise ValueError('You must provide an email address')
                

        user = self.create_user(
            email = email,
            username = username,
            role = role, 
            first_name = first_name,
            mid_name = mid_name,
            password= password,
            last_name = last_name,
            gender = gender,
            dob = dob, 
            phone_number = phone_number,
            **other_fields 
        )

        user.save(using = self._db)
        return user

class CustomUser(AbstractBaseUser, PermissionsMixin):
    roles = [
        ('au', 'admin'),
        ('cu', 'certified_user'),
        ('nu', 'normanl_user'),
    ]
    genders = [
        ('m', 'male'),
        ('f', 'female')
    ]
    
    email = models.EmailField(unique=True)
    username = models.CharField(max_length=150, unique=True)
    role = models.CharField(max_length=2, choices=roles)
    created_at = models.DateTimeField(auto_now_add=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    first_name = models.CharField(max_length=150)
    mid_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    gender = models.CharField(max_length=1, choices=genders)
    dob = models.DateField()
    phone_number = models.CharField(max_length=15)
    status_message = models.CharField(max_length=200)
    # region = 
    #profile_image

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'role', 'first_name', 'mid_name', 'last_name',
                       'gender', 'dob', 'phone_number']
    objects = CustomUserManager()

    def __str__(self):
        return self.username

