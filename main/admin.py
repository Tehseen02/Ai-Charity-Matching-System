from django.contrib import admin
from .models import DonorProfile, Charity, Donation


@admin.register(DonorProfile)
class DonorProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "donation_type", "budget", "location")
    search_fields = ("user__username", "location", "donation_type")
    list_filter = ("donation_type", "location")


@admin.register(Charity)
class CharityAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "ai_confidence", "location")
    search_fields = ("name", "category", "location")
    list_filter = ("category", "location")


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = ('id', 'email', 'amount', 'created_at')
    search_fields = ("email", "charity__name")
    list_filter = ("created_at", "charity")

