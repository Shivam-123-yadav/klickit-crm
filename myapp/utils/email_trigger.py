# # email_sender.py
# from django.core.mail import send_mail
# from django.conf import settings
# import os

# # Configure Django settings if not already configured
# if not settings.configured:
#     import django
#     from django.conf import settings
    
#     settings.configure(
#         EMAIL_BACKEND='django.core.mail.backends.smtp.EmailBackend',
#         EMAIL_HOST='smtp.gmail.com',
#         EMAIL_PORT=587,
#         EMAIL_USE_TLS=True,
#         EMAIL_HOST_USER='deepak.klickit@gmail.com',  # Replace with your actual email
#         EMAIL_HOST_PASSWORD='jjl osf o wiyq',  # Replace with your actual app password
#         DEFAULT_FROM_EMAIL='deepak.klickit@gmail.com',
#     )
#     django.setup()

# def send_email_via_django():
#     try:
#         send_mail(
#             subject='Test Email from Django',
#             message='Hello! This is a test email sent from Django using Gmail SMTP.',
#             from_email=settings.EMAIL_HOST_USER,
#             recipient_list=['bapu44@gmail.com'],  # Replace with recipient email
#             fail_silently=False,
#         )
#         print("Email sent successfully!")
#         return True
#     except Exception as e:
#         print(f"Failed to send email: {e}")
#         return False

# # Run the function
# if __name__ == "__main__":
#     send_email_via_django()

# email_sender.py - CORRECTED VERSION
from django.core.mail import send_mail
from django.conf import settings
import os

# Configure Django settings if not already configured
if not settings.configured:
    import django
    from django.conf import settings
    
    settings.configure(
        EMAIL_BACKEND='django.core.mail.backends.smtp.EmailBackend',
        EMAIL_HOST='smtp.gmail.com',
        EMAIL_PORT=587,
        EMAIL_USE_TLS=True,
        EMAIL_HOST_USER='deepak.klickit@gmail.com',  # Replace with your actual email
        # EMAIL_HOST_PASSWORD='jjl osf o wiyq', 
        EMAIL_HOST_PASSWORD='ofvc jpji yrpm xbqs', 
        DEFAULT_FROM_EMAIL='deepak.klickit@gmail.com',
    )
    django.setup()

def send_email_via_django():
    try:
        send_mail(
            subject='Test Email from Django',
            message='Hello! This is a test email sent from Django using Gmail SMTP.',
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=['bapu44@gmail.com'],  # ✅ Valid recipient email
            fail_silently=False,
        )
        print("✅ Email sent successfully!")
        return True
    except Exception as e:
        print(f"❌ Failed to send email: {e}")
        return False

# Run the function
if __name__ == "__main__":
    send_email_via_django()