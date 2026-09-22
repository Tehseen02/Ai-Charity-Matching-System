from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Sum
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.urls import reverse
from django.contrib import messages
import openai, json, io

from .models import DonorProfile, Charity, Donation

# Optional PDF support
try:
    from reportlab.pdfgen import canvas
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False

# -------------------- Causes --------------------
CAUSES = [
    "Education", "Health", "Environment", "Animals",
    "Poverty", "Arts & Culture", "Human Rights", "Disaster Relief"
]

# -------------------- Home --------------------
from django.shortcuts import render
from .models import Charity

def home(request):
    charities = Charity.objects.all()
    return render(request, 'main/home.html', {'charities': charities})


# -------------------- Chatbot --------------------
@csrf_exempt
def chatbot_response(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            user_message = data.get("message", "").strip()
            if not user_message:
                return JsonResponse({"reply": "Please enter a message."})

            openai.api_key = settings.OPENAI_API_KEY
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a friendly AI assistant helping users with charity donations."},
                    {"role": "user", "content": user_message}
                ]
            )
            reply = response.choices[0].message["content"]
            return JsonResponse({"reply": reply})
        except Exception as e:
            return JsonResponse({"reply": f"Error contacting OpenAI server: {str(e)}"})
    return JsonResponse({"reply": "Invalid request."})

# -------------------- Register --------------------
def register_page(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        password = request.POST.get("password")

        if not name or not email or not password:
            return render(request, "main/register.html", {"error": "All fields are required."})

        if User.objects.filter(username=email).exists():
            return render(request, "main/register.html", {"error": "Email already registered."})

        user = User.objects.create_user(username=email, email=email, password=password)
        user.first_name = name
        user.save()

        return redirect("login")

    return render(request, "main/register.html")

# -------------------- Login --------------------
def login_page(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        user = authenticate(username=email, password=password)

        if user:
            login(request, user)
            profile, _ = DonorProfile.objects.get_or_create(user=user)
            if not profile.causes or not profile.donation_type:
                return redirect("profile_setup")
            return redirect("dashboard")

        return render(request, "main/login.html", {"error": "Invalid credentials"})

    return render(request, "main/login.html")

# -------------------- Logout --------------------
@login_required
def logout_view(request):
    logout(request)
    return redirect("home")

# -------------------- Static Pages --------------------
def find_charities(request):
    return render(request, 'main/find_charities.html')

def about(request):
    return render(request, 'main/about.html')

# -------------------- Profile Setup --------------------
@login_required
def profile_setup(request):
    profile, _ = DonorProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        profile.causes = request.POST.getlist("causes")
        profile.donation_type = request.POST.get("donation_type")
        profile.budget = request.POST.get("budget")
        profile.location = request.POST.get("location")
        profile.save()
        return redirect("dashboard")

    return render(request, "main/profile_setup.html", {
        "profile": profile,
        "causes": CAUSES
    })

# -------------------- Dashboard --------------------
@login_required
def dashboard(request):
    user = request.user
    donor, _ = DonorProfile.objects.get_or_create(user=user)

    if not donor.causes or not donor.donation_type:
        return redirect("profile_setup")

    def normalize_causes(value):
        if not value:
            return set()
        if isinstance(value, list):
            return set(v.strip() for v in value)
        return set(v.strip() for v in value.split(","))

    donor_causes = normalize_causes(donor.causes)

    matched_charities = []
    for charity in Charity.objects.all():
        charity_causes = normalize_causes(charity.causes)
        score = len(donor_causes.intersection(charity_causes))
        if score > 0:
            charity.ai_confidence = min(95, 65 + score * 10)
            matched_charities.append(charity)

    matched_charities.sort(key=lambda c: c.ai_confidence, reverse=True)

    donation_history = Donation.objects.filter(
        donor=donor
    ).select_related("charity").order_by("-created_at")

    total_donated = donation_history.aggregate(
        total=Sum("amount")
    )["total"] or 0
    total_donated = int(total_donated)

    ai_insights = (
        f"Based on your interest in {', '.join(list(donor_causes)[:2])}, "
        "our AI highlights these as high-impact areas."
        if donor_causes else
        "Begin selecting your causes to unlock AI-driven insights."
    )

    return render(request, "main/dashboard.html", {
        "donor": donor,
        "matched_charities": matched_charities,
        "donation_history": donation_history,
        "total_donated": total_donated,
        "ai_insights": ai_insights,
        "ai_suggestions": [
            "Consider monthly donations for long-term impact",
            "Support charities aligned with multiple causes",
            "Review impact reports before repeat donations"
        ],
        "ai_donation_amount": donor.budget or 500
    })

# -------------------- Charity Detail --------------------
def charity_detail(request, pk):
    charity = get_object_or_404(Charity, id=pk)
    donations = Donation.objects.filter(charity=charity)

    return render(request, "main/charity_detail.html", {
        "charity": charity,
        "total_received": donations.aggregate(total=Sum('amount'))['total'] or 0,
        "donation_count": donations.count(),
        "unique_donors": donations.values('donor').distinct().count(),
        "related_charities": Charity.objects.exclude(id=charity.id)[:6],
        "user_donation": donations.filter(donor__user=request.user).first() if request.user.is_authenticated else None
    })

# -------------------- Donate --------------------
@login_required
def donate(request, charity_id):
    charity = get_object_or_404(Charity, id=charity_id)

    if request.method == "POST":
        amount = float(request.POST.get("amount"))
        method = request.POST.get("method")
        donor, _ = DonorProfile.objects.get_or_create(user=request.user)

        donation = Donation.objects.create(
            donor=donor,
            charity=charity,
            amount=amount,
            payment_method=method
        )

        return redirect("payment_page", donation_id=donation.id)

    return render(request, "main/donate.html", {
        "charity": charity,
        "quick_amounts": [100, 250, 500, 1000],
        "ai_recommended_amount": 500
    })

# -------------------- Payment Pages --------------------
@login_required
def payment_page(request, donation_id):
    donation = get_object_or_404(Donation, id=donation_id, donor__user=request.user)
    return render(request, "main/payment.html", {"donation": donation})

@login_required
def payment_success(request, donation_id):
    donation = get_object_or_404(Donation, id=donation_id, donor__user=request.user)

    # Send receipt email (once)
    if not donation.receipt_sent:
        try:
            from django.core.mail import send_mail
            send_mail(
                subject=f'Thank you for your donation ❤️',
                message=(
                    f"Thank you for supporting {donation.charity.name}!\n\n"
                    f"Amount: ₹{donation.amount}\n"
                    f"Payment ID: {donation.payment_id}\n\n"
                    f"Your support truly matters."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[donation.email] if donation.email else [],
                fail_silently=True,
            )
        except Exception:
            pass
        donation.receipt_sent = True
        donation.save(update_fields=['receipt_sent'])

    return render(request, 'main/payment_success.html', {
        'donation': donation
    })

@login_required
def payment_failure(request):
    return render(request, 'main/payment_failure.html')

# -------------------- Receipt --------------------
@login_required
def download_receipt(request, donation_id):
    donation = get_object_or_404(Donation, id=donation_id, donor__user=request.user)
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer)
    p.drawString(100, 750, f"Donation Receipt ₹{donation.amount}")
    p.showPage()
    p.save()
    buffer.seek(0)
    return HttpResponse(buffer, content_type="application/pdf")

# -------------------- Search --------------------
def search_charities(request):
    query = request.GET.get("q", "")
    charities = Charity.objects.all()

    if query:
        charities = charities.filter(Q(name__icontains=query))

    return render(request, "main/search.html", {
        "charities": charities,
        "causes": CAUSES
    })

# -------------------- AI Chat --------------------
@csrf_exempt
def ai_chat(request):
    data = json.loads(request.body)
    msg = data.get("message", "").lower()
    reply = "I can help you with charity recommendations and donations."
    return JsonResponse({"reply": reply})

# -------------------- Save Donation (DUMMY / AJAX) --------------------
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from .models import Donation, Charity, DonorProfile

@csrf_exempt
@login_required
def save_donation(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)

            charity = get_object_or_404(Charity, id=data.get("charity_id"))
            donor, _ = DonorProfile.objects.get_or_create(user=request.user)

            # Create donation safely
            donation = Donation.objects.create(
                donor=donor,
                user=request.user,
                charity=charity,
                amount=data.get("amount"),
                payment_method=data.get("method"),
                txn_id=data.get("payment_id"),  # Simulated transaction ID
                email=data.get("email", request.user.email)
            )

            return JsonResponse({"success": True, "donation_id": donation.id})
        except Exception as e:
            print("Error saving donation:", e)
            return JsonResponse({"success": False, "error": str(e)}, status=500)

    return JsonResponse({"success": False, "error": "Invalid request"}, status=400)


# views.py
from django.http import JsonResponse
import json

AI_QA = {
    # General questions
    "what is charity hub": "Charity Hub is a platform that connects donors with verified charities to make giving easier and more impactful.",
    "how does this platform work": "You can browse charities, create an account, donate securely, and track your impact.",
    "how do i register": "Click Register and fill in your details to create an account.",
    "how do i login": "Click Login and enter your email and password to access your account.",
    "how do i donate": "Log in, choose a charity, click Donate, and follow the instructions.",
    "is it safe to donate": "Yes! All donations are processed securely and go directly to verified charities.",
    "can i donate anonymously": "Yes, you can choose to donate anonymously during the donation process.",
    "what payment methods are accepted": "We accept credit/debit cards, PayPal, and other secure payment options.",
    "can i track my donations": "Yes, your dashboard shows all your donations and their impact.",
    "how can i find charities": "Use the search or filter options to find charities by cause, location, or impact.",
    "what causes can i support": "You can support Education, Health, Environment, Animal Welfare, Poverty Relief, and more.",
    "can i volunteer": "Yes! Some charities offer volunteer opportunities. Check each charity's page.",
    "how often should i donate": "It’s up to you! You can donate once or set up recurring donations.",
    "can i donate internationally": "Yes, we support donations to charities worldwide, depending on their registration.",
    "how do i update my profile": "Go to your dashboard and click Edit Profile to update your information.",
    "can i change my password": "Yes, use the Change Password option in your dashboard.",
    "what is impact tracking": "Impact tracking lets you see how your donations are making a difference.",
    "how are charities verified": "We verify charities using government records and independent checks to ensure legitimacy.",
    "can i suggest a charity": "Yes, submit a charity suggestion through the 'Suggest Charity' form.",
    "how do i contact support": "Use the Contact Us form or email support@charityhub.com.",
    
    # Donation-specific questions
    "can i donate to multiple charities at once": "Yes, select multiple charities and split your donation between them.",
    "can i set up recurring donations": "Yes, choose the recurring option when donating.",
    "what is the minimum donation amount": "The minimum donation amount is $5.",
    "can i get a receipt for my donation": "Yes, you will receive a digital receipt immediately after donating.",
    "is my payment information safe": "Absolutely! We use industry-standard encryption and secure payment gateways.",
    
    # Charity matching questions
    "can you suggest a charity": "Tell me your interests, and I can suggest charities that match them.",
    "how do you match charities": "We match charities based on your interests, location, and donation preferences.",
    "what causes do you recommend": "Based on your profile, we can suggest causes you may care about most.",
    
    # Account-related questions
    "what if i forget my password": "Click 'Forgot Password' on the login page to reset your password.",
    "can i delete my account": "Yes, contact support to permanently delete your account.",
    "how do i change my email": "Go to your dashboard and edit your profile to update your email.",
    
    # Platform features
    "what is a dashboard": "Your dashboard shows your donation history, matched charities, and impact reports.",
    "can i see donation statistics": "Yes, your dashboard provides detailed donation statistics and progress charts.",
    "can i save favorite charities": "Yes, use the 'Add to Favorites' button on each charity's page.",
    "do you offer notifications": "Yes, you can enable notifications for new charities and campaigns.",
    
    # Security & privacy
    "is my data safe": "Yes, we take data security seriously and follow strict privacy policies.",
    "do you share my information": "No, we never share your personal data with third parties without consent.",
    
    # Miscellaneous
    "can i donate gifts instead of money": "Currently, we only support monetary donations.",
    "can i donate in someone else's name": "Yes, you can make a donation as a gift for someone else.",
    "how can i help": "You can donate, volunteer, or share our platform with others to support charities.",
    "are there any fees": "No, 100% of your donation goes directly to the selected charity.",
    "how do i cancel a donation": "Contact support immediately; if the donation hasn't been processed, it can be canceled.",
    "can i get tax benefits": "Yes, donations to eligible charities may be tax-deductible. Check your receipt.",
    "how do i leave feedback": "Use the Feedback form in your dashboard or contact support.",
    "can i chat with a charity directly": "Currently, messaging is not supported, but you can visit the charity's official website.",
    "can i create a fundraising campaign": "Yes, registered users can create fundraising campaigns under certain rules.",
    "do you support cryptocurrency donations": "Not yet, but we plan to support crypto donations in the future.",
    "how do i share a charity with friends": "Use the Share button on each charity page to send links via email or social media.",
    "what if a charity is no longer active": "We regularly verify charities, and inactive charities are removed from the platform.",
    "can i set donation reminders": "Yes, use the recurring donation option or reminders in your dashboard.",
    "do you offer mobile app": "Not yet, but our platform is mobile-friendly on all devices.",
    "can i see my total donations": "Yes, your dashboard shows the total amount you’ve donated.",
    "how do i report an issue": "Use the Report button on any charity page or contact support.",
    "what languages are supported": "Currently, the platform supports English, with more languages coming soon.",
    "can i print my donation history": "Yes, you can download or print your donation history from the dashboard.",
    "how do i donate":"Step-by-step: Log in → Select charity → Donate → Payment → Receipt.",
    "donation process": "Here’s how to donate: Log in, choose a charity, enter amount, pay securely, and get your receipt.",
    "thank you": "You're welcome! 😊 I'm happy to help.",
    "thanks": "Anytime! Glad I could assist you.",
    "thank you so much": "My pleasure! Your support makes a difference.",
    "thanks a lot": "You're very welcome! Keep making a positive impact.",
    "i am grateful": "It’s wonderful to hear that! Thank you for supporting charities.",
    "much appreciated": "I appreciate your kind words! Let’s keep helping others together.",
    "thank you": "You're welcome! 😊 Would you like me to suggest more charities to support?"




    # add more questions here
}

def ai_chat(request):
    if request.method == "POST":
        data = json.loads(request.body)
        msg = data.get("message", "").lower()
        reply = "Sorry, I didn't understand."
        for key in AI_QA:
            if key in msg:
                reply = AI_QA[key]
                break
        return JsonResponse({"reply": reply})




def ai_chat(request):
    if request.method == "POST":
        data = json.loads(request.body)
        msg = data.get("message", "").lower()

        reply = "Sorry, I didn't understand."

        # Check for charity suggestion request
        if "suggest a charity" in msg:
            user_interests = []  # Example: get from user profile or session
            if request.user.is_authenticated:
                # Suppose your User model has a profile with interests stored as list
                user_interests = request.user.profile.interests  # adjust based on your model

            matches = Charity.objects.filter(cause__in=user_interests)[:5]
            if matches:
                reply = "I suggest these charities: " + ", ".join([c.name for c in matches])
            else:
                reply = "I couldn't find charities matching your interests."

        # Otherwise check predefined Q&A
        else:
            for key in AI_QA:
                if key in msg:
                    reply = AI_QA[key]
                    break

        return JsonResponse({"reply": reply})



import json
from django.http import JsonResponse
from .models import Charity

def ai_chat(request):
    if request.method == "POST":
        data = json.loads(request.body)
        msg = data.get("message", "").lower()
        reply = "Sorry, I didn't understand. Could you rephrase?"

        # Check if msg matches a predefined question
        if msg in AI_QA:
            reply = AI_QA[msg]

        # If user says yes after AI asks charity suggestions
        elif msg in ["yes", "sure", "please", "okay"]:
            user_interests = []
            if request.user.is_authenticated:
                try:
                    # Replace 'interests' with your actual Profile field
                    user_interests = request.user.profile.interests
                except AttributeError:
                    user_interests = []

            matches = Charity.objects.filter(cause__in=user_interests)[:5]

            if matches.exists():
                reply = "Here are some charities you might like: " + ", ".join([c.name for c in matches])
            else:
                reply = "I couldn't find charities matching your interests right now."

        # Optional: handle "no" after AI asks charity suggestions
        elif msg in ["no", "not now", "maybe later"]:
            reply = "No problem! Let me know anytime you want charity suggestions."

        return JsonResponse({"reply": reply})

    return JsonResponse({"reply": "Invalid request method."})
