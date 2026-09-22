from django.core.management.base import BaseCommand
from main.models import Charity

class Command(BaseCommand):
    help = "Seed the database with sample charity data"

    def handle(self, *args, **kwargs):
        charities = [
            {
                "name": "Red Cross",
                "causes": ["Health", "Disaster Relief"],
                "category": "Health",
                "location": "Global"
            },
            {
                "name": "WWF",
                "causes": ["Environment", "Animals"],
                "category": "Environment",
                "location": "Global"
            },
            {
                "name": "Teach For India",
                "causes": ["Education", "Poverty"],
                "category": "Education",
                "location": "India"
            },
            {
                "name": "Doctors Without Borders",
                "causes": ["Health", "Human Rights"],
                "category": "Health",
                "location": "Global"
            },
            {
                "name": "Amnesty International",
                "causes": ["Human Rights", "Arts & Culture"],
                "category": "Human Rights",
                "location": "Global"
            },
            {
                "name": "Greenpeace",
                "causes": ["Environment", "Animals"],
                "category": "Environment",
                "location": "Global"
            },
            {
                "name": "UNICEF",
                "causes": ["Education", "Health", "Poverty"],
                "category": "Child Welfare",
                "location": "Global"
            }
        ]

        created_count = 0
        for c in charities:
            obj, created = Charity.objects.get_or_create(
                name=c["name"],
                defaults={
                    "causes": c["causes"],
                    "category": c["category"],
                    "location": c["location"]
                }
            )
            if created:
                created_count += 1

        self.stdout.write(self.style.SUCCESS(f"Seeded {created_count} charities successfully!"))


import random
from main.models import Charity

# Extended causes list
CAUSES = [
    "Education",
    "Health",
    "Environment",
    "Animals",
    "Poverty",
    "Arts & Culture",
    "Human Rights",
    "Disaster Relief",
    "Water & Sanitation",
    "Women Empowerment",
    "Child Welfare",
    "Elderly Care",
    "Mental Health",
    "Refugees & Migration",
    "Community Development",
    "Food Security",
    "Sustainable Agriculture",
    "Climate Action",
    "Technology for Good",
    "Public Safety",
    "Sports & Recreation",
    "Science & Research",
    "Emergency Relief",
    "Clean Energy",
    "Vocational Training"
]

# Optional categories
CATEGORIES = [
    "Education", "Health", "Environment", "Human Rights", "Animals",
    "Disaster Relief", "Community", "Arts & Culture", "Technology"
]

# Clear existing charities (optional)
# Charity.objects.all().delete()

# Create 20 sample charities
for i in range(1, 21):
    charity_name = f"Charity {i}"
    selected_causes = random.sample(CAUSES, k=random.randint(2, 5))
    category = random.choice(CATEGORIES)
    description = f"{charity_name} works to improve {', '.join(selected_causes)}."
    
    Charity.objects.create(
        name=charity_name,
        description=description,
        causes=selected_causes,
        category=category,
        ai_confidence=random.randint(60, 95)
    )

print("Sample charities created successfully!")
