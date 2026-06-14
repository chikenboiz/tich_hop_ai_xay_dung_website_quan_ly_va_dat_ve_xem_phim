import os
import sys
import django
sys.path.append(r'd:\CinemaProject')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from bookings.models import Booking
from bookings.utils import create_momo_payment
from django.conf import settings
from django.test import RequestFactory

# Force MOMO_USE_SIMULATION to False
settings.MOMO_USE_SIMULATION = False

booking = Booking.objects.last()
factory = RequestFactory()
request = factory.get('/')
request.META['HTTP_HOST'] = 'perky-obituary-flashbulb.ngrok-free.dev'

res = create_momo_payment(booking, request)
import json
print("Result:", json.dumps(res, ensure_ascii=True))
