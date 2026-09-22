from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# ==================== Donor Profile ====================
class DonorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='donorprofile')
    causes = models.JSONField(default=list, blank=True)
    donation_type = models.CharField(max_length=50, blank=True)
    budget = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    location = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.user.username


# ==================== Charity ====================
class Charity(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    causes = models.JSONField(default=list, blank=True)
    category = models.CharField(max_length=255, blank=True, null=True)
    impact_metrics = models.JSONField(default=dict, blank=True)
    ai_confidence = models.IntegerField(default=0)
    website = models.URLField(blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    image = models.ImageField(upload_to='charities/', blank=True, null=True)

    def __str__(self):
        return self.name


# ==================== Donation ====================
class Donation(models.Model):
    """
    Complete, safe Donation model:
    - Compatible with your existing views & donate.html JS
    - Keeps donor → DonorProfile
    - Keeps user → User (optional, auto-linked)
    - Stores payment, email, transaction info
    """

    donor = models.ForeignKey(
        DonorProfile,
        on_delete=models.CASCADE,
        related_name="donations",
        null=True,
        blank=True
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="donations",
        null=True,
        blank=True
    )

    charity = models.ForeignKey(
        Charity,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=64, blank=True, null=True)
    email = models.EmailField()

    # Simulated / Razorpay transaction IDs
    txn_id = models.CharField(max_length=128, unique=True, blank=True, null=True)
    razorpay_payment_id = models.CharField(max_length=128, blank=True, null=True)
    razorpay_order_id = models.CharField(max_length=128, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=256, blank=True, null=True)

    # Receipt
    receipt_file = models.CharField(max_length=256, blank=True, null=True)
    receipt_sent = models.BooleanField(default=False)

    created_at = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        # 🔒 Auto-sync user from donor if not manually set
        if self.donor and not self.user:
            self.user = self.donor.user
        super().save(*args, **kwargs)

    def __str__(self):
        user_email = self.user.username if self.user else self.email
        return f"{user_email} - ₹{self.amount}"
