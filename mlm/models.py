from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models
from django.utils.crypto import get_random_string
from django.core.validators import MinValueValidator
from django.conf import settings
from decimal import Decimal

# --- Custom User Manager (Required for AbstractBaseUser) ---
class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        return self.create_user(email, password, **extra_fields)

# --- Tier and Rank Mappings ---
TIER_CHOICES = (
    (1999, '₹1999'),
    (2999, '₹2999'),
    (5999, '₹5999'),
)

def get_rank_from_tier(tier_amount):
    # 1999 -> Rank 1, 2999 -> Rank 2, 5999 -> Rank 3
    return {1999: 1, 2999: 2, 5999: 3}.get(tier_amount, 0)

# --- User Model ---
class User(AbstractBaseUser, PermissionsMixin):
    full_name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=15, unique=True)
    
    # MLM Fields
    referral_code = models.CharField(max_length=10, unique=True, blank=True) # Unique referral code
    
    # Self-referential ForeignKey for the upline/referrer
    referrer = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='downlines', # Level 1 downlines
        help_text="The user who referred this user (Upline)"
    )
    
    tier_amount = models.IntegerField(choices=TIER_CHOICES) # Registration amount
    rank = models.IntegerField(default=0) # Automatically set based on tier
    
    wallet_balance = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    ) # Total earned wallet balance

    # Standard Django fields
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    
    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name', 'phone_number', 'tier_amount']

    def save(self, *args, **kwargs):
        if not self.pk: # Only on creation
            # Generate unique referral code
            if not self.referral_code:
                self.referral_code = get_random_string(10).upper()
            # Set rank based on tier
            self.rank = get_rank_from_tier(self.tier_amount)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email

# --- Commission Record Model (Optional, but good practice for history) ---
class Commission(models.Model):
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='received_commissions', on_delete=models.CASCADE) # The upline who gets the commission
    source_user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='generated_commissions', on_delete=models.CASCADE) # The new user who registered
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    percentage = models.DecimalField(max_digits=5, decimal_places=2)
    level = models.IntegerField() # 1 to 5
    registration_amount = models.DecimalField(max_digits=10, decimal_places=2)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Commission of {self.amount} for {self.recipient.email} (Level {self.level})"