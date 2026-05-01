from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.contrib.auth.models import Group
from django.db.models import Q, F


# Create your models here.
class CustomUserManager(BaseUserManager):
    def create_user(self, email, username, password, first_name, 
                    mid_name, last_name, gender, dob, phone_number, role = "nu", **other_fields):

        if not email:
            raise ValueError('You must provide an email address')
                
        user: CustomUser = self.model(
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
        user.set_password(password)
        user.save(using = self._db)

        user_group, _ = Group.objects.get_or_create(name = "User")
        user.groups.add(user_group)

        if user.role == "nu":
            normal_user_group, _ = Group.objects.get_or_create(name = "Normal_user")
            user.groups.add(normal_user_group)
        
        elif user.role == "cu":
            certified_user_group, _ = Group.objects.get_or_create(name = "Certified_user")
            user.groups.add(certified_user_group)
        
        UserSettings.objects.create(user_id = user)

        return user

    def create_superuser(self, email, username, password, first_name, 
                    mid_name, last_name, gender, dob, phone_number, **other_fields):
        

        other_fields.setdefault('is_staff', True)  
        other_fields.setdefault('is_superuser', True)

        user: CustomUser = self.create_user(
            email = email,
            username = username,
            role = "au", 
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

        admin_user_group, _ = Group.objects.get_or_create(name = "Admin_user")
        user.groups.add(admin_user_group)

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
    role = models.CharField(max_length=2, choices=roles, null=False, blank=False, default="nu")
    created_at = models.DateTimeField(auto_now_add=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    first_name = models.CharField(max_length=150)
    mid_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    gender = models.CharField(max_length=1, choices=genders)
    dob = models.DateField()
    phone_number = models.CharField(max_length=15)
    status_message = models.CharField(max_length=200, blank=True)
    # region = 
    #profile_image

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'first_name', 'mid_name', 'last_name',
                       'gender', 'dob', 'phone_number']
    objects = CustomUserManager()

    def __str__(self):
        return self.username

def profile_image_path(instance, filename):
    return f'profile_images/user_{instance.id}/{filename}'

class UserSettings(models.Model):
    theme_choices = (
        ('black theme', 'black theme'),
        ('white theme', 'white theme')
    )
    language_choices = (
        ('Arabic', 'Arabic'),
        ('English', 'English')
    )
    profile_image = models.ImageField(upload_to=profile_image_path,
        null=True,
        blank=True
    )
    user_id = models.OneToOneField(CustomUser, on_delete=models.CASCADE, null=False, blank=False)
    theme = models.CharField(max_length=20, choices=theme_choices, default='white theme')
    language = models.CharField(max_length=20, choices=language_choices, default='English')
    is_only_contact_chat = models.BooleanField(default=False)


class UserContactList(models.Model):
    owner_id = models.ForeignKey(CustomUser, on_delete=models.CASCADE, null=False, blank=False, related_name='contact_list_owner')
    contact_user_id = models.ForeignKey(CustomUser, on_delete=models.CASCADE, null=False, blank=False, related_name='contacted_user_id')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~Q(owner_id=F('contact_user_id')),
                name='owner_id_not_equal_contact_user_id'
            )
        ]
        unique_together = ('owner_id', 'contact_user_id') 


class UserBlockList(models.Model):
    owner_id = models.ForeignKey(CustomUser, on_delete=models.CASCADE, null=False, blank=False, related_name='block_list_owner')
    blocked_user_id = models.ForeignKey(CustomUser, on_delete=models.CASCADE, null=False, blank=False, related_name='blocked_user_id')
    blocked_at = models.DateTimeField(auto_now_add=True)


def certification_cv_path(instance, filename):
    return f'certification_CVs/user_{instance.user_id}/{filename}'


class CertificationRequest(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    
    user_id = models.ForeignKey(CustomUser, on_delete=models.CASCADE, null=False, blank=False, related_name='certification_requests')
    cv = models.FileField(upload_to=certification_cv_path, null=False, blank=False)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='certification_reviews')
    rejection_reason = models.TextField(null=True, blank=True)

    class Meta:
        ordering = ('-created_at',)
        unique_together = ('user_id', 'status')  # Only one pending request per user

