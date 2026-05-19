from django.conf import settings
from django.contrib.auth.decorators import login_required
from datetime import datetime
from decimal import Decimal
from ..models import *
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from django.db import IntegrityError, transaction  
import os
import uuid
import base64
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.utils import timezone
from django.core.mail import send_mail 
from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags


def send_email_quotion(request):
    pass

