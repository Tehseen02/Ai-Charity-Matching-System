from django.core.management.base import BaseCommand
from main.models import Charity


IMPACT_TEMPLATES = {
    "Health": {
        "patients_treated": "1M+",
        "medical_camps": 500,
        "countries_served": 40
    },
    "Education": {
        "students_supported": "500K+",
        "schools_partnered": 1200,
        "literacy_programs": 300
    },
    "Environment": {
        "trees_planted": "10M+",
        "projects_completed": 450,
        "countries_active": 35
    },
    "Human Rights": {
        "cases_supported": 250000,
        "countries_monitored": 150,
        "campaigns_run": 600
    },
    "Disaster Relief": {
        "disasters_responded": 1200,
        "people_helped": "5M+",
        "emergency_funds": "₹2B+"
    },
    "Animals": {
        "animals_rescued": 800000,
        "sanctuaries_supported": 300,
        "countries_active": 25
    },
    "Arts & Culture": {
        "artists_supported": 50000,
        "projects_funded": 1200,
        "countries_reached": 60
    },
    "Technology": {
        "communities_connected": 200000,
        "tech_programs": 150,
        "countries_active": 30
    },
    "Community": {
        "local_projects": 2000,
        "volunteers_engaged": 100000,
        "families_supported": "1M+"
    },
    "Child Welfare": {
        "children_supported": "2M+",
        "orphanages_helped": 800,
        "education_centers": 400
    }
}

DESCRIPTION_TEMPLATES = {
    "Health": "Providing essential healthcare and medical support to communities worldwide.",
    "Education": "Empowering students through education and literacy programs.",
    "Environment": "Protecting the environment through sustainable initiatives.",
    "Human Rights": "Advocating for human rights and social justice globally.",
    "Disaster Relief": "Responding to disasters and providing emergency aid to affected communities.",
    "Animals": "Rescuing animals and supporting sanctuaries and wildlife initiatives.",
    "Arts & Culture": "Supporting artists and promoting cultural projects worldwide.",
    "Technology": "Bringing technology access and education to underserved communities.",
    "Community": "Strengthening local communities through volunteer and development projects.",
    "Child Welfare": "Improving the lives of children through care and education programs."
}
class Command(BaseCommand):
    help = "Fill impact_metrics for all charities safely"

    def handle(self, *args, **kwargs):
        count = 0
        for charity in Charity.objects.all():
            if not charity.impact_metrics:
                charity.impact_metrics = IMPACT_TEMPLATES.get(
                    charity.category,
                    {"impact": "Positive social impact"}
                )
                charity.save()
                count += 1

        self.stdout.write(self.style.SUCCESS(
            f"Impact metrics added to {count} charities"
        ))
