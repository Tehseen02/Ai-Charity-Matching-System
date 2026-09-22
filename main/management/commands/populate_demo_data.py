# main/management/commands/populate.py
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from main.models import DonorProfile, Charity, Donation
from django.db import transaction
import random
import decimal

class Command(BaseCommand):
    help = 'Populate demo donors, charities, and donations'

    @transaction.atomic
    def handle(self, *args, **kwargs):
        # -------------------- Users --------------------
        if User.objects.count() == 0:
            self.stdout.write("Creating demo users...")
            for i in range(1, 6):
                user = User.objects.create_user(username=f'donor{i}', password='password123', email=f'donor{i}@example.com')
                DonorProfile.objects.create(user=user, location=random.choice(["Pune", "Delhi", "Mumbai", "Bangalore"]))
        donors = DonorProfile.objects.all()

        # -------------------- Charities --------------------
        charity_data = [
            {
                "name": "Red Cross",
                "description": "Providing emergency assistance., The Red Cross provides emergency assistance, disaster relief, and education in communities worldwide. They focus on health services, disaster preparedness, and humanitarian aid.",
                "causes": ["Health", "Disaster Relief", "Emergency Aid"],
                "category": "Health",
                "location": "Global",
                "website": "https://www.redcross.org/"
            },
            {
                "name": "World Wildlife Fund",
                "description": "Protecting wildlife and nature., WWF works to conserve nature and reduce the most pressing threats to the diversity of life on Earth. They focus on wildlife conservation, climate action, and sustainable resource management.",
                "causes": ["Environment", "Wildlife Conservation", "Climate Change"],
                "category": "Environment",
                "location": "Global",
                "website": "https://www.worldwildlife.org/"
            },
            {
                "name": "Green Planet",
                "description": "Environment NGO, Green Planet works to combat climate change through tree plantation drives, waste reduction programs, and sustainability awareness campaigns.",
                "causes": ["Environment", "Climate Change", "Tree Plantation"],
                "category": "Environment",
                "location": "Delhi, India",
                "website": "https://greenplanet.org"
            },
            {
                "name": "Animal Care",
                "description": "Animal rescue, Animal Care works to rescue abandoned animals, provide medical treatment, and run shelters to give them a safe and healthy environment.",
                "causes": ["Animal Welfare", "Animal Rescue", "Shelter", "Medical Aid"],
                "category": "Animals",
                "location": "Mumbai, India",
                "website": "https://animalcare.org"
            }
        ]

        for data in charity_data:
            charity, created = Charity.objects.get_or_create(
                name=data['name'],
                defaults={
                    "description": data['description'],
                    "causes": data['causes'],
                    "category": data['category'],
                    "location": data['location'],
                    "website": data['website']
                }
            )
            if created:
                self.stdout.write(f"Created charity: {charity.name}")

        charities = Charity.objects.all()

        # -------------------- Donations --------------------
        self.stdout.write("Creating demo donations...")
        for charity in charities:
            # Ensure each charity has 3–6 donations
            for _ in range(random.randint(3, 6)):
                donor = random.choice(donors)
                amount = decimal.Decimal(random.randint(100, 5000))
                Donation.objects.create(donor=donor, charity=charity, amount=amount)

        self.stdout.write(self.style.SUCCESS("Demo data populated successfully!"))
