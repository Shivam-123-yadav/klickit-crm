import json
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from ..models import UserProfile
from django.contrib.auth import authenticate, login
from django.db.models import Q
from django.contrib.auth import logout
from django.shortcuts import render
from django.contrib.auth import authenticate, login, get_user_model

User = get_user_model()


@csrf_exempt
def login_user(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST method allowed"}, status=405)

    try:
        data = json.loads(request.body)

        login_credential = data.get("email") or data.get("username")
        password = data.get("password")

        if not login_credential or not password:
            return JsonResponse(
                {"error": "Email/Username and password are required"},
                status=400
            )
        try:
            user_obj = User.objects.get(
                Q(username=login_credential) | Q(email=login_credential)
            )
        except User.DoesNotExist:
            return JsonResponse({"error": "User not found"}, status=404)
        if not user_obj.is_active:
            return JsonResponse({"error": "User account is disabled"}, status=403)
        try:
            user_profile = UserProfile.objects.get(user=user_obj)
            if not user_profile.is_active:
                return JsonResponse({
                    "error": "Your account is deactivated. Please contact administration."
                }, status=403)
        except UserProfile.DoesNotExist:
            return JsonResponse({
                "error": "User profile not found. Please contact administration."
            }, status=403)

        user = authenticate(
            request,
            username=user_obj.username,
            password=password
        )
        if user is None:
            return JsonResponse({"error": "Invalid password"}, status=401)
        login(request, user)
        return JsonResponse({
            "status": True,
            "message": "Login successful",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": user_profile.role,
                "is_active": user_profile.is_active
            }
        }, status=200)

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON format"}, status=400)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
def logout_user(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST method allowed"}, status=405)
    try:
        if request.user.is_authenticated:
            logout(request)
            return JsonResponse({"message": "Logout successful"}, status=200)
        else:
            return JsonResponse({"message": "No user is currently logged in"}, status=200)
            
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)