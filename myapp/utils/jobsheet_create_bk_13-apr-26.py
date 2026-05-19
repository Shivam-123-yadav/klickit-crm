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




# =======================email integrations=======================================



def call_email_api_directly(job_sheet, customer, request, send_notification=False):
    """Send email notifications for new service job"""
    if send_notification:
        return {
            'success': True,
            'message': 'Email skipped as send_notification is True/1',
            'skipped': True
        }

    try:
        created_by_email = request.user.email
        branch_id = job_sheet.branch.id if job_sheet.branch else ""
        job_link = f"https://crm.klickitsolutions.in/jobsheet_create_page_mail?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
        customer_name = f"{customer.first_name} {customer.last_name}"

        branch = job_sheet.branch
        branch_name = branch.name if branch else ""
        branch_address = branch.address if branch else ""
        branch_phone = branch.contact_no if branch else ""
        branch_email = branch.email if branch else ""

        contact_html = ""
        if branch_phone:
            contact_html += f"<br>Ph: {branch_phone}"
        if branch_email:
            contact_html += f"<br>Email: <a href='mailto:{branch_email}'>{branch_email}</a>"

        formatted_address = branch_address.replace(",", "<br>") if branch_address else ""

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <body style="margin:0; padding:0; background-color:#f2f2f2; font-family: Arial, sans-serif;">
        <table width="600" cellpadding="0" cellspacing="0" 
            style="background:#ffffff; padding:20px; border-radius:6px; margin-left:20px;">
            <tr>
                <td style="padding-bottom:15px;">
                    <h3 style="margin:0;">{branch_name}</h3>
                </td>
            </tr>
            <tr>
                <td>
                    <p style="font-size:18px; margin:0 0 10px 0;">
                        <strong>Hi {customer_name},</strong>
                    </p>
                    <p style="color:#555; margin:0 0 20px 0;">
                        Thank you for reporting your product for service. Please find your job sheets below.
                    </p>
                    <div style="margin:20px 0;">
                        <a href="{job_link}" 
                           style="background-color:#2ca5b8; color:#ffffff; padding:12px 25px; 
                                  text-decoration:none; border-radius:5px; font-weight:bold; letter-spacing:1px; display:inline-block;">
                           JOBSHEET
                        </a>
                    </div>
                    <hr style="border:none; border-top:1px solid #ddd; margin:20px 0;">
                    <p style="color:#555; margin:0 0 10px 0;">
                        If the button above doesn't work, paste the below link into your browser.
                    </p>
                    <p style="margin:0 0 20px 0;">
                        <a href="{job_link}" style="color:#1a73e8;">{job_link}</a>
                    </p>
                    <p style="margin:0 0 10px 0;">Thank you,</p>
                    <p style="margin:0; color:#333;">
                        <strong>{branch_name}</strong><br>
                        {formatted_address}
                        {contact_html}
                    </p>
                </td>
            </tr>
        </table>
        </body>
        </html>
        """

        text_content = strip_tags(html_content)


        email = EmailMultiAlternatives(
            subject=f"Job Sheet Created - #{job_sheet.job_sheet_number}",
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[customer.email_id],
        )
        email.attach_alternative(html_content, "text/html")
        email.send()


        if created_by_email:
            admin_email = EmailMultiAlternatives(
                subject=f"New Job Sheet #{job_sheet.job_sheet_number}",
                body=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[created_by_email],
            )
            admin_email.attach_alternative(html_content, "text/html")
            admin_email.send()

        return {
            "success": True,
            "message": f"Email sent to {customer.email_id} and {created_by_email}",
            "customer_email": customer.email_id,
            "your_email": created_by_email
        }

    except Exception as e:
        print("EMAIL ERROR:", str(e))
        return {"success": False, "error": str(e)}



@csrf_exempt
@login_required
def create_service_job_api(request):
    if request.method == 'POST':
        try:
            if request.content_type and 'multipart/form-data' in request.content_type:
                data = request.POST.dict()
                files = request.FILES
                customer_data = json.loads(data.get('customer', '{}'))
                product_data = json.loads(data.get('product', '{}'))
                received_items_data = json.loads(data.get('received_items', '[]'))
                job_sheet_data = json.loads(data.get('job_sheet', '{}'))
                product_images_data = json.loads(data.get('product_images', '{}'))
            else:
                data = json.loads(request.body)
                customer_data = data.get('customer', {})
                product_data = data.get('product', {})
                received_items_data = data.get('received_items', [])
                job_sheet_data = data.get('job_sheet', {})
                product_images_data = data.get('product_images', {})
                files = {}


            customer_required_fields = ['first_name', 'last_name', 'email_id', 'mobile_number']
            missing_customer_fields = [
                field for field in customer_required_fields
                if not str(customer_data.get(field, '')).strip()
            ]

            if missing_customer_fields:
                return JsonResponse({
                    'status': 'error',
                    'message': f'Missing required customer fields: {", ".join(missing_customer_fields)}'
                }, status=400)

            email = customer_data['email_id'].strip()
            if email and '@' not in email:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Invalid email format'
                }, status=400)

            mobile_number = customer_data['mobile_number'].strip()
            if len(mobile_number) < 10:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Mobile number must be at least 10 digits'
                }, status=400)

            mobile_exists = CustomerInformations.objects.filter(mobile_number=mobile_number).exists()
            
            if mobile_exists:
                return JsonResponse({
                    'status': 'error',
                    'message': f'Mobile number {mobile_number} already exists in database'
                }, status=400)
            
            with transaction.atomic():
                created_by = request.user


                customer = CustomerInformations.objects.create(
                    surname=customer_data.get('surname', '').strip(),
                    first_name=customer_data['first_name'].strip(),
                    last_name=customer_data['last_name'].strip(),
                    mobile_number=mobile_number,
                    alternate_mobile_number=customer_data.get('alternate_mobile_number', '').strip(),
                    email_id=email,
                    address1=customer_data.get('address1', '').strip(),
                    address2=customer_data.get('address2', '').strip(),
                    gstin=customer_data.get('gstin', '').strip(),
                    created_by=created_by,
                    is_active=True
                )


                try:
                    branch = Branch.objects.get(id=product_data['branch_id'])
                except Branch.DoesNotExist:
                    return JsonResponse({
                        'status': 'error',
                        'message': f'Invalid branch ID: {product_data["branch_id"]}'
                    }, status=400)

                CustomerBranch.objects.get_or_create(customer=customer, branch=branch)


                reported_problems = []
                if product_data.get('reported_problems'):
                    if isinstance(product_data['reported_problems'], str):
                        try:
                            reported_problems = json.loads(product_data['reported_problems'])
                            if not isinstance(reported_problems, list):
                                reported_problems = [reported_problems]
                        except json.JSONDecodeError:
                            problems_str = product_data['reported_problems'].strip()
                            if problems_str:
                                reported_problems = [p.strip() for p in problems_str.replace('\n', ',').split(',') if p.strip()]
                    elif isinstance(product_data['reported_problems'], list):
                        reported_problems = product_data['reported_problems']
                
                reported_problems = [str(problem).strip() for problem in reported_problems if str(problem).strip()]


                estimated_cost = product_data.get('estimated_cost', 0.0)
                advance_paid = product_data.get('advance_paid', 0.0)
                
                product = ProductInformations.objects.create(
                    product_type=product_data['product_type'].strip(),
                    brand=product_data['brand'].strip(),
                    model_name=product_data.get('model_name', '').strip(),
                    model_number=product_data.get('model_number', '').strip(),
                    serial_number_1=product_data.get('serial_number_1', '').strip(),
                    serial_number_2=product_data.get('serial_number_2', '').strip(),
                    status=product_data.get('status', 'non_warranty'),
                    color=product_data.get('color', '').strip(),
                    configuration=product_data.get('configuration', '').strip(),
                    password_info=product_data.get('password_info', '').strip(),
                    product_condition=product_data.get('product_condition', '').strip(),
                    estimated_cost=float(estimated_cost) if estimated_cost else 0.0,
                    advance_paid=float(advance_paid) if advance_paid else 0.0,
                    reported_problems=reported_problems,
                    customer=customer,
                    branch=branch,
                    created_by=created_by
                )


                assignee_id = job_sheet_data.get('assignee_id')
                assignee = None
                
                if assignee_id:
                    try:
                        assignee = User.objects.get(id=assignee_id)
                    except User.DoesNotExist:
                        assignee = request.user
                else:
                    assignee = request.user


                expected_completion_date = job_sheet_data.get('expected_completion_date')
                if expected_completion_date:
                    try:
                        expected_completion_date = datetime.strptime(expected_completion_date, '%Y-%m-%d').date()
                    except (ValueError, TypeError):
                        expected_completion_date = None

                current_status = job_sheet_data.get('current_status', 'OPEN')
                send_notifications = job_sheet_data.get('send_notifications', False)

                job_sheet = JobSheet.objects.create(
                    customer=customer,
                    product=product,
                    branch=branch,
                    service_type=job_sheet_data.get('service_type', 'carry_in'),
                    current_assignee=assignee,
                    current_status=current_status,
                    expected_completion_date=expected_completion_date,
                    send_notifications=send_notifications,
                    created_by=created_by,
                    is_active=True
                )


                product_image = None
                if product_images_data or files:
                    def get_upload_path(instance, filename):
                        job_sheet_number = job_sheet.job_sheet_number
                        folder_name = str(job_sheet_number).replace('/', '_').replace('\\', '_')
                        name, ext = os.path.splitext(filename)
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                        unique_filename = f"{name}_{timestamp}{ext}"
                        return os.path.join('images', folder_name, unique_filename)
                    
                    product_image = ProductImage.objects.create(
                        product=product,
                        condition_of_product=product_images_data.get('condition_of_product', '')
                    )
                    
                    image_fields = ['image1', 'image2', 'image3', 'image4', 'image5', 
                                   'image6', 'image7', 'image8', 'image9', 'image10']
                    

                    for field_name in image_fields:
                        if field_name in files:
                            file_obj = files[field_name]
                            if file_obj.size <= 5 * 1024 * 1024:
                                ext = os.path.splitext(file_obj.name)[1].lower()
                                if ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']:
                                    upload_path = get_upload_path(product_image, file_obj.name)
                                    saved_path = default_storage.save(upload_path, file_obj)
                                    setattr(product_image, field_name, saved_path)
                    

                    for field_name in image_fields:
                        if field_name in product_images_data and not getattr(product_image, field_name):
                            image_data = product_images_data[field_name]
                            if image_data and isinstance(image_data, str) and image_data.startswith('data:image'):
                                try:
                                    format, imgstr = image_data.split(';base64,')
                                    ext = format.split('/')[-1]
                                    if ext not in ['jpeg', 'jpg', 'png', 'gif', 'webp']:
                                        ext = 'jpg'
                                    
                                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                                    filename = f"{field_name}_{timestamp}.{ext}"
                                    upload_path = get_upload_path(product_image, filename)
                                    
                                    image_content = ContentFile(base64.b64decode(imgstr), name=filename)
                                    saved_path = default_storage.save(upload_path, image_content)
                                    setattr(product_image, field_name, saved_path)
                                except Exception as e:
                                    print(f"DEBUG: Failed to process base64 image for {field_name}: {str(e)}")
                    
                    product_image.save()


                created_received_items = []
                if received_items_data and isinstance(received_items_data, list):
                    for item_data in received_items_data:
                        if item_data.get('item_name'):
                            received_item = ReceivedItems.objects.create(
                                job_sheet=job_sheet,
                                item_name=item_data['item_name'].strip(),
                                reference_number=item_data.get('reference_number', '').strip()
                            )
                            created_received_items.append({
                                'id': received_item.id,
                                'item_name': received_item.item_name,
                                'reference_number': received_item.reference_number
                            })


                remarks = job_sheet_data.get('remarks', '').strip()
                if not remarks:
                    if assignee == created_by:
                        remarks = "Job sheet created and self-assigned"
                    else:
                        remarks = f"Job sheet created and assigned to {assignee.get_full_name()}"

                send_assignee_sms = job_sheet_data.get('send_assignee_sms', False)
                send_customer_sms = job_sheet_data.get('send_customer_sms', False)
                
                history_entry = JobSheetHistory.objects.create(
                    job_sheet=job_sheet,
                    action_by=created_by,
                    assignee=assignee,
                    status=current_status,
                    remarks=remarks,
                    sms_sent_to_assignee=send_assignee_sms,
                    sms_sent_to_customer=send_customer_sms
                )
                
                if send_assignee_sms or send_customer_sms:
                    history_entry.sms_sent_at = timezone.now()
                    history_entry.save()


                response_data = {
                    'status': 'success',
                    'message': f'New service job lead created successfully with JobSheet #{job_sheet.job_sheet_number}',
                    'job_sheet_number': job_sheet.job_sheet_number,
                    'job_sheet_id': job_sheet.id,
                    'current_status': job_sheet.current_status,
                    'current_assignee_id': job_sheet.current_assignee.id if job_sheet.current_assignee else None,
                    'current_assignee_name': job_sheet.current_assignee.get_full_name() if job_sheet.current_assignee else None,
                    'is_self_assigned': assignee == created_by,
                    'remarks': remarks,
                    'history_id': history_entry.id,
                    'received_items': created_received_items,
                    'received_items_count': len(created_received_items),
                    'sms_preferences': {
                        'send_assignee_sms': send_assignee_sms,
                        'send_customer_sms': send_customer_sms,
                        'sms_tracked_at': history_entry.sms_sent_at.strftime('%Y-%m-%d %H:%M:%S') if history_entry.sms_sent_at else None
                    }
                }
                

                if product_image:
                    image_urls = []
                    for img in product_image.get_images_list():
                        if img and img.url:
                            image_urls.append(request.build_absolute_uri(img.url))
                    
                    response_data['product_images'] = {
                        'id': product_image.id,
                        'images_count': product_image.get_images_count(),
                        'image_urls': image_urls,
                        'condition_of_product': product_image.condition_of_product,
                        'image_date': product_image.image_date.strftime('%Y-%m-%d'),
                        'storage_path': os.path.join(settings.MEDIA_ROOT, str(job_sheet.job_sheet_number), 'images')
                    }

                email_sent_status = None
                if send_notifications == False or send_notifications == 0:
                    print(f"DEBUG: send_notifications is 0/False - TRIGGERING email")
                    try:
                        email_result = call_email_api_directly(job_sheet, customer, request, send_notifications)
                        email_sent_status = email_result
                        
                        if email_result.get('success'):
                            print(f"DEBUG: ✅ Email sent successfully!")
                            print(f"DEBUG:   - To Customer: {email_result.get('customer_email')}")
                            print(f"DEBUG:   - To You: {email_result.get('your_email')}")
                        else:
                            print(f"DEBUG: ❌ Failed to send email: {email_result.get('error')}")
                    except Exception as email_error:
                        print(f"DEBUG: ❌ Exception while sending email: {str(email_error)}")
                        email_sent_status = {'success': False, 'error': str(email_error)}
                else:
                    print(f"DEBUG: send_notifications is 1/True - SKIPPING email")
                    email_sent_status = {'success': True, 'message': 'Email skipped because send_notifications = 1', 'skipped': True}

                if email_sent_status:
                    response_data['email_notification'] = {
                        'send_notifications_value': send_notifications,
                        'triggered': True if (send_notifications == False or send_notifications == 0) else False,
                        'success': email_sent_status.get('success', False),
                        'message': email_sent_status.get('message', ''),
                        'skipped': email_sent_status.get('skipped', False),
                    }
                    
                    if email_sent_status.get('success') and not email_sent_status.get('skipped'):
                        response_data['email_notification']['customer_email'] = email_sent_status.get('customer_email')

                return JsonResponse(response_data, status=201)

        except IntegrityError as e:
            print(f"DEBUG: IntegrityError caught: {str(e)}")
            return JsonResponse({
                'status': 'error',
                'message': f'Database integrity error: {str(e)}'
            }, status=400)

        except Exception as e:
            print(f"DEBUG: General exception caught: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'status': 'error',
                'message': f'Failed to create service job: {type(e).__name__}: {str(e)}'
            }, status=500)

    return JsonResponse({
        'status': 'error',
        'message': 'Only POST method is allowed'
    }, status=405)




# previous code working


# @csrf_exempt
# @login_required
# def create_service_job_api(request):
#     if request.method == 'POST':
#         try:
#             if request.content_type and 'multipart/form-data' in request.content_type:
#                 data = request.POST.dict()
#                 files = request.FILES
#                 customer_data = json.loads(data.get('customer', '{}'))
#                 product_data = json.loads(data.get('product', '{}'))
#                 received_items_data = json.loads(data.get('received_items', '[]'))
#                 job_sheet_data = json.loads(data.get('job_sheet', '{}'))
#                 product_images_data = json.loads(data.get('product_images', '{}'))
#             else:
#                 data = json.loads(request.body)
#                 customer_data = data.get('customer', {})
#                 product_data = data.get('product', {})
#                 received_items_data = data.get('received_items', [])
#                 job_sheet_data = data.get('job_sheet', {})
#                 product_images_data = data.get('product_images', {})
#                 files = {}

#             customer_required_fields = ['first_name', 'last_name', 'email_id', 'mobile_number']
#             missing_customer_fields = [
#                 field for field in customer_required_fields
#                 if not str(customer_data.get(field, '')).strip()
#             ]

#             if missing_customer_fields:
#                 return JsonResponse({
#                     'status': 'error',
#                     'message': f'Missing required customer fields: {", ".join(missing_customer_fields)}'
#                 }, status=400)

#             email = customer_data['email_id'].strip()
#             if email and '@' not in email:
#                 return JsonResponse({
#                     'status': 'error',
#                     'message': 'Invalid email format'
#                 }, status=400)

#             mobile_number = customer_data['mobile_number'].strip()
#             if len(mobile_number) < 10:
#                 return JsonResponse({
#                     'status': 'error',
#                     'message': 'Mobile number must be at least 10 digits'
#                 }, status=400)

#             mobile_exists = CustomerInformations.objects.filter(mobile_number=mobile_number).exists()
#             print(f"DEBUG: Checking mobile {mobile_number} - exists: {mobile_exists}")
            
#             if mobile_exists:
#                 return JsonResponse({
#                     'status': 'error',
#                     'message': f'Mobile number {mobile_number} already exists in database'
#                 }, status=400)
            
#             with transaction.atomic():
#                 created_by = request.user

#                 customer = CustomerInformations.objects.create(
#                     surname=customer_data.get('surname', '').strip(),
#                     first_name=customer_data['first_name'].strip(),
#                     last_name=customer_data['last_name'].strip(),
#                     mobile_number=mobile_number,
#                     alternate_mobile_number=customer_data.get('alternate_mobile_number', '').strip(),
#                     email_id=email,
#                     address1=customer_data.get('address1', '').strip(),
#                     address2=customer_data.get('address2', '').strip(),
#                     gstin=customer_data.get('gstin', '').strip(),
#                     created_by=created_by,
#                     is_active=True
#                 )
#                 print(f"DEBUG: Customer created with ID {customer.id}, mobile {customer.mobile_number}")

#                 try:
#                     branch = Branch.objects.get(id=product_data['branch_id'])
#                     print(f"DEBUG: Branch found: {branch.id} - {branch.name}")
#                 except Branch.DoesNotExist:
#                     return JsonResponse({
#                         'status': 'error',
#                         'message': f'Invalid branch ID: {product_data["branch_id"]}'
#                     }, status=400)

#                 CustomerBranch.objects.get_or_create(
#                     customer=customer,
#                     branch=branch
#                 )
#                 print(f"DEBUG: CustomerBranch created/updated")

#                 reported_problems = []
#                 if product_data.get('reported_problems'):
#                     if isinstance(product_data['reported_problems'], str):
#                         try:
#                             reported_problems = json.loads(product_data['reported_problems'])
#                             if not isinstance(reported_problems, list):
#                                 reported_problems = [reported_problems]
#                         except json.JSONDecodeError:
#                             problems_str = product_data['reported_problems'].strip()
#                             if problems_str:
#                                 reported_problems = [p.strip() for p in problems_str.replace('\n', ',').split(',') if p.strip()]
#                     elif isinstance(product_data['reported_problems'], list):
#                         reported_problems = product_data['reported_problems']
                
#                 reported_problems = [str(problem).strip() for problem in reported_problems if str(problem).strip()]
#                 print(f"DEBUG: Reported problems: {reported_problems}")

#                 estimated_cost = product_data.get('estimated_cost')
#                 advance_paid = product_data.get('advance_paid')

#                 if estimated_cost is not None:
#                     try:
#                         estimated_cost = float(estimated_cost)
#                     except (ValueError, TypeError):
#                         estimated_cost = 0.0
                
#                 if advance_paid is not None:
#                     try:
#                         advance_paid = float(advance_paid)
#                     except (ValueError, TypeError):
#                         advance_paid = 0.0
    
#                 product = ProductInformations.objects.create(
#                     product_type=product_data['product_type'].strip(),
#                     brand=product_data['brand'].strip(),
#                     model_name=product_data.get('model_name', '').strip(),
#                     model_number=product_data.get('model_number', '').strip(),
#                     serial_number_1=product_data.get('serial_number_1', '').strip(),
#                     serial_number_2=product_data.get('serial_number_2', '').strip(),
#                     status=product_data.get('status', 'non_warranty'),
#                     color=product_data.get('color', '').strip(),
#                     configuration=product_data.get('configuration', '').strip(),
#                     password_info=product_data.get('password_info', '').strip(),
#                     product_condition=product_data.get('product_condition', '').strip(),
#                     estimated_cost=estimated_cost, 
#                     advance_paid=advance_paid,     
#                     reported_problems=reported_problems,  
#                     customer=customer,
#                     branch=branch,
#                     created_by=created_by
#                 )
#                 print(f"DEBUG: Product created with ID {product.id}")

#                 assignee_id = job_sheet_data.get('assignee_id')
#                 assignee = None
                
#                 if assignee_id:
#                     try:
#                         assignee = User.objects.get(id=assignee_id)
#                         print(f"DEBUG: Assignee found: {assignee.id} - {assignee.get_full_name()}")
#                     except User.DoesNotExist:
#                         assignee = request.user
#                         print(f"DEBUG: Assignee ID {assignee_id} not found, using request.user: {assignee.id}")
#                 else:
#                     assignee = request.user
#                     print(f"DEBUG: No assignee_id provided, using request.user: {assignee.id}")

#                 expected_completion_date = job_sheet_data.get('expected_completion_date')
#                 if expected_completion_date:
#                     try:
#                         expected_completion_date = datetime.strptime(expected_completion_date, '%Y-%m-%d').date()
#                         print(f"DEBUG: Expected completion date: {expected_completion_date}")
#                     except (ValueError, TypeError):
#                         expected_completion_date = None

#                 current_status = job_sheet_data.get('current_status', 'OPEN')
#                 print(f"DEBUG: Current status: {current_status}")
                
#                 send_notifications = job_sheet_data.get('send_notifications', False)
#                 print(f"DEBUG: Send notifications: {send_notifications}")

#                 job_sheet = JobSheet.objects.create(
#                     customer=customer,
#                     product=product,
#                     branch=branch,
#                     service_type=job_sheet_data.get('service_type', 'carry_in'),
#                     current_assignee=assignee,
#                     current_status=current_status,
#                     expected_completion_date=expected_completion_date,
#                     send_notifications=send_notifications,
#                     created_by=created_by,
#                     is_active=True
#                 )
#                 print(f"DEBUG: Job sheet created with ID {job_sheet.id}, auto-generated number: {job_sheet.job_sheet_number}")


#                 product_image = None
#                 if product_images_data or files:

#                     def get_upload_path(instance, filename):
     
#                         job_sheet_number = job_sheet.job_sheet_number

#                         folder_name = str(job_sheet_number).replace('/', '_').replace('\\', '_')

#                         name, ext = os.path.splitext(filename)
#                         timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
#                         unique_filename = f"{name}_{timestamp}{ext}"
  
#                         # return os.path.join(folder_name, 'images', unique_filename)
#                         return os.path.join('images' , folder_name , unique_filename)
                    

#                     product_image = ProductImage.objects.create(
#                         product=product,
#                         condition_of_product=product_images_data.get('condition_of_product', '')
#                     )
                    
#                     image_fields = ['image1', 'image2', 'image3', 'image4', 'image5', 
#                                    'image6', 'image7', 'image8', 'image9', 'image10']
                    
#                     for field_name in image_fields:
#                         field = product_image._meta.get_field(field_name)
#                         original_upload_to = field.upload_to
#                         field.upload_to = get_upload_path
                    
#                     for field_name in image_fields:
#                         if field_name in files:
#                             file_obj = files[field_name]
#                             if file_obj.size > 5 * 1024 * 1024:
#                                 print(f"DEBUG: File {field_name} exceeds 5MB limit")
#                                 continue
#                             ext = os.path.splitext(file_obj.name)[1].lower()
#                             if ext not in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']:
#                                 print(f"DEBUG: Invalid file extension {ext} for {field_name}")
#                                 continue
                            
#                             upload_path = get_upload_path(product_image, file_obj.name)
#                             saved_path = default_storage.save(upload_path, file_obj)
#                             setattr(product_image, field_name, saved_path)
#                             print(f"DEBUG: Saved {field_name} from uploaded file to: {saved_path}")
                    
#                     for field_name in image_fields:
#                         if field_name in product_images_data and not getattr(product_image, field_name):
#                             image_data = product_images_data[field_name]
#                             if image_data and isinstance(image_data, str) and image_data.startswith('data:image'):
#                                 try:
#                                     format, imgstr = image_data.split(';base64,')
#                                     ext = format.split('/')[-1]
#                                     if ext not in ['jpeg', 'jpg', 'png', 'gif', 'webp']:
#                                         ext = 'jpg'
                                    
#                                     timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
#                                     filename = f"{field_name}_{timestamp}.{ext}"
#                                     upload_path = get_upload_path(product_image, filename)
                                    
#                                     image_content = ContentFile(base64.b64decode(imgstr), name=filename)
#                                     saved_path = default_storage.save(upload_path, image_content)
#                                     setattr(product_image, field_name, saved_path)
#                                     print(f"DEBUG: Saved {field_name} from base64 data to: {saved_path}")
#                                 except Exception as e:
#                                     print(f"DEBUG: Failed to process base64 image for {field_name}: {str(e)}")
#                                     continue
                    

#                     product_image.save()
                    

#                     for field_name in image_fields:
#                         field = product_image._meta.get_field(field_name)
#                         field.upload_to = original_upload_to
                    
  
#                     saved_images = []
#                     for field_name in image_fields:
#                         img = getattr(product_image, field_name)
#                         if img and img.name:
#                             full_path = os.path.join(settings.MEDIA_ROOT, img.name)
#                             saved_images.append({
#                                 'field': field_name,
#                                 'relative_path': img.name,
#                                 'full_path': full_path,
#                                 'exists': os.path.exists(full_path),
#                                 'size': img.size if hasattr(img, 'size') else None
#                             })
#                             print(f"DEBUG: Image saved - Field: {field_name}, Path: {full_path}, Exists: {os.path.exists(full_path)}")
                    
#                     print(f"DEBUG: Product images created with ID {product_image.id}, images count: {product_image.get_images_count()}")
#                     print(f"DEBUG: Saved images: {saved_images}")


#                 created_received_items = []
#                 if received_items_data and isinstance(received_items_data, list):
#                     for item_data in received_items_data:
#                         if item_data.get('item_name'):
#                             received_item = ReceivedItems.objects.create(
#                                 job_sheet=job_sheet,
#                                 item_name=item_data['item_name'].strip(),
#                                 reference_number=item_data.get('reference_number', '').strip()
#                             )
#                             created_received_items.append({
#                                 'id': received_item.id,
#                                 'item_name': received_item.item_name,
#                                 'reference_number': received_item.reference_number
#                             })
#                     print(f"DEBUG: Created {len(created_received_items)} received items")

#                 remarks = job_sheet_data.get('remarks', '').strip()
#                 if not remarks:
#                     if assignee == created_by:
#                         remarks = "Job sheet created and self-assigned"
#                     else:
#                         remarks = f"Job sheet created and assigned to {assignee.get_full_name()}"
#                 print(f"DEBUG: Remarks: {remarks}")

#                 send_assignee_sms = job_sheet_data.get('send_assignee_sms', False)
#                 send_customer_sms = job_sheet_data.get('send_customer_sms', False)
#                 print(f"DEBUG: SMS - assignee: {send_assignee_sms}, customer: {send_customer_sms}")
                
#                 history_entry = JobSheetHistory.objects.create(
#                     job_sheet=job_sheet,
#                     action_by=created_by,
#                     assignee=assignee,
#                     status=current_status,
#                     remarks=remarks,
#                     sms_sent_to_assignee=send_assignee_sms,
#                     sms_sent_to_customer=send_customer_sms
#                 )
#                 print(f"DEBUG: History entry created with ID {history_entry.id}")
                
#                 if send_assignee_sms or send_customer_sms:
#                     history_entry.sms_sent_at = timezone.now()
#                     history_entry.save()
#                     print(f"DEBUG: SMS sent time updated: {history_entry.sms_sent_at}")

#                 response_data = {
#                     'status': 'success',
#                     'message': f'New service job lead created successfully with JobSheet #{job_sheet.job_sheet_number}',
#                     'job_sheet_number': job_sheet.job_sheet_number,
#                     'job_sheet_id': job_sheet.id,
#                     'current_status': job_sheet.current_status,
#                     'current_assignee_id': job_sheet.current_assignee.id,
#                     'current_assignee_name': job_sheet.current_assignee.get_full_name(),
#                     'is_self_assigned': assignee == created_by,
#                     'remarks': remarks,
#                     'history_id': history_entry.id,
#                     'received_items': created_received_items,
#                     'received_items_count': len(created_received_items),
#                     'sms_preferences': {
#                         'send_assignee_sms': send_assignee_sms,
#                         'send_customer_sms': send_customer_sms,
#                         'sms_tracked_at': history_entry.sms_sent_at.strftime('%Y-%m-%d %H:%M:%S') if history_entry.sms_sent_at else None
#                     }
#                 }
                
#                 if product_image:
#                     image_urls = []
#                     for img in product_image.get_images_list():
#                         if img and img.url:
#                             image_urls.append(request.build_absolute_uri(img.url))
                    
#                     response_data['product_images'] = {
#                         'id': product_image.id,
#                         'images_count': product_image.get_images_count(),
#                         'image_urls': image_urls,
#                         'condition_of_product': product_image.condition_of_product,
#                         'image_date': product_image.image_date.strftime('%Y-%m-%d'),
#                         'storage_path': os.path.join(settings.MEDIA_ROOT, str(job_sheet.job_sheet_number), 'images')
#                     }

#                 return JsonResponse(response_data, status=201)

#         except IntegrityError as e:
#             print(f"DEBUG: IntegrityError caught: {str(e)}")
#             if 'mobile_number' in str(e):
#                 return JsonResponse({
#                     'status': 'error',
#                     'message': f'Mobile number already exists: {str(e)}'
#                 }, status=400)
#             else:
#                 return JsonResponse({
#                     'status': 'error',
#                     'message': f'Database integrity error: {str(e)}'
#                 }, status=400)

#         except Exception as e:
#             print(f"DEBUG: General exception caught: {type(e).__name__}: {str(e)}")
#             import traceback
#             traceback.print_exc()  
#             return JsonResponse({
#                 'status': 'error',
#                 'message': f'Failed to create service job: {type(e).__name__}: {str(e)}'
#             }, status=500)

#     return JsonResponse({
#         'status': 'error',
#         'message': 'Only POST method is allowed'
#     }, status=405)






@csrf_exempt
@login_required
def search_customers_api(request):
    """
    SEARCH API: Search customers by email, name, or mobile number
    Supports both GET and POST methods
    """
    try:
        if request.method == 'GET':
            search_term = request.GET.get('search', '').strip()
            search_type = request.GET.get('type', 'all')
            limit = request.GET.get('limit', 10)
        elif request.method == 'POST':
            search_term = request.POST.get('search', '').strip()
            search_type = request.POST.get('type', 'all')
            limit = request.POST.get('limit', 10)
        else:
            return JsonResponse({
                'status': 'error',
                'message': 'Only GET and POST methods are allowed'
            }, status=405)
        
        try:
            limit = int(limit)
        except (ValueError, TypeError):
            limit = 10
        
        if not search_term:
            return JsonResponse({
                'status': 'error',
                'message': 'Search term is required'
            }, status=400)
        
        valid_search_types = ['all', 'email', 'name', 'mobile']
        if search_type not in valid_search_types:
            return JsonResponse({
                'status': 'error',
                'message': f'Invalid search type. Use: {", ".join(valid_search_types)}'
            }, status=400)
        
        current_branch = None
        if hasattr(request.user, 'userprofile') and request.user.userprofile.branch:
            current_branch = request.user.userprofile.branch
        
        customers = CustomerInformations.objects.filter(is_active=True)
        
        if current_branch:
            customers = customers.filter(customer_branches__branch=current_branch)
        
        if search_type == 'email':
            customers = customers.filter(email_id__icontains=search_term)
        elif search_type == 'name':
            customers = customers.filter(
                Q(first_name__icontains=search_term) |
                Q(last_name__icontains=search_term)
            )
        elif search_type == 'mobile':
            customers = customers.filter(
                Q(mobile_number__icontains=search_term) |
                Q(alternate_mobile_number__icontains=search_term)
            )
        else: 
            customers = customers.filter(
                Q(first_name__icontains=search_term) |
                Q(last_name__icontains=search_term) |
                Q(mobile_number__icontains=search_term) |
                Q(alternate_mobile_number__icontains=search_term) |
                Q(email_id__icontains=search_term)
            )
        
        customers = customers.distinct()[:limit]
        
        results = []
        for customer in customers:
            full_name = f"{customer.first_name or ''} {customer.last_name or ''}".strip()
            
            products = ProductInformations.objects.filter(
                customer=customer
            )
            
            if current_branch:
                products = products.filter(branch=current_branch)
            
            products = products.select_related('branch').order_by('-created_at')
            
            products_list = []
            total_products = products.count()
            
            for product in products:
                reported_problems = product.reported_problems
                if isinstance(reported_problems, list):
                    reported_problems_str = ", ".join(str(problem) for problem in reported_problems[:3])  
                    if len(reported_problems) > 3:
                        reported_problems_str += f"... (+{len(reported_problems) - 3} more)"
                else:
                    reported_problems_str = str(reported_problems) if reported_problems else ""
                
                products_list.append({
                    'id': product.id,
                    'product_type': product.product_type,
                    'brand': product.brand,
                    'model_name': product.model_name,
                    'model_number': product.model_number,
                    'serial_number_1': product.serial_number_1 or '',
                    'serial_number_2': product.serial_number_2 or '',
                    'status': product.status or '',
                    'reported_problems': reported_problems_str,
                    'problem_description': product.problem_description or '',
                    'product_condition': product.product_condition or '',
                    'estimated_cost': float(product.estimated_cost) if product.estimated_cost else None,
                    'advance_paid': float(product.advance_paid) if product.advance_paid else None,
                    'branch_name': product.branch.name if product.branch else '',
                    'created_at': product.created_at.strftime('%Y-%m-%d %H:%M'),
                })
            
            address = ""
            if customer.address1:
                address += customer.address1
            if customer.address2:
                if address:
                    address += ", "
                address += customer.address2
            
            results.append({
                'id': customer.id,
                'first_name': customer.first_name or '',
                'last_name': customer.last_name or '',
                'mobile_number': customer.mobile_number,
                'alternate_mobile_number': customer.alternate_mobile_number or '',
                'email_id': customer.email_id or '',
                'address': address,
                'gstin': customer.gstin or '',
                'total_products': total_products,
                'products': products_list, 
                'created_at': customer.created_at.strftime('%Y-%m-%d')
            })
        
        return JsonResponse({
            'status': 'success',
            'count': len(results),
            'customers': results
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Search failed: {str(e)}'
        }, status=500)




# create new device(products)



@csrf_exempt
@login_required
def add_product_to_existing_customer_api(request):
    """
    CREATE/UPDATE API: Add new product OR update existing product for existing customer
    - If product_id provided and belongs to customer: UPDATE existing product
    - If no product_id or doesn't belong to customer: CREATE new product
    Always creates a new job sheet
    """
    if request.method == 'POST':
        try:
            try:
                data = json.loads(request.body)
            except json.JSONDecodeError:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Invalid JSON data'
                }, status=400)
            
            customer_id = data.get('customer_id')
            if not customer_id:
                return JsonResponse({
                    'status': 'error',
                    'message': 'customer_id is required'
                }, status=400)
            
            try:
                customer = CustomerInformations.objects.get(id=customer_id, is_active=True)
            except CustomerInformations.DoesNotExist:
                return JsonResponse({
                    'status': 'error',
                    'message': f'Customer with ID {customer_id} does not exist or is inactive'
                }, status=400)
            
            product_data = data.get('product', {})
            received_items_data = data.get('received_items', [])
            job_sheet_data = data.get('job_sheet', {})
            
            product_required_fields = ['product_type', 'brand', 'branch_id']
            missing_product_fields = []
            for field in product_required_fields:
                if field not in product_data or not str(product_data.get(field, '')).strip():
                    missing_product_fields.append(field)
            
            if missing_product_fields:
                return JsonResponse({
                    'status': 'error',
                    'message': f'Missing required product fields: {", ".join(missing_product_fields)}'
                }, status=400)
            
            with transaction.atomic():
                created_by = request.user
                product_id = product_data.get('id')
                product_action = 'new_product_created'
                is_existing_product = False
                
                try:
                    branch = Branch.objects.get(id=product_data['branch_id'])
                except Branch.DoesNotExist:
                    return JsonResponse({
                        'status': 'error',
                        'message': f'Invalid branch ID: {product_data["branch_id"]}'
                    }, status=400)
                
                CustomerBranch.objects.get_or_create(
                    customer=customer,
                    branch=branch,
                    defaults={'created_at': datetime.now()}
                )
                
                existing_product = None
                if product_id:
                    try:
                        existing_product = ProductInformations.objects.get(
                            id=product_id,customer=customer
                        )
                        product_action = 'existing_product_updated'
                        is_existing_product = True
                    except ProductInformations.DoesNotExist:
                        product_action = 'new_product_created'
                        is_existing_product = False
                        existing_product = None
                
                serial_number_1 = product_data.get('serial_number_1', '').strip()
                existing_products_count = 0
                if serial_number_1:
                    query = ProductInformations.objects.filter(serial_number_1=serial_number_1)
                    if is_existing_product and product_id:
                        query = query.exclude(id=product_id)
                    existing_products_count = query.count()
                
                reported_problems = []
                if product_data.get('reported_problems'):
                    if isinstance(product_data['reported_problems'], str):
                        try:
                            reported_problems = json.loads(product_data['reported_problems'])
                            if not isinstance(reported_problems, list):
                                reported_problems = [reported_problems]
                        except json.JSONDecodeError:
                            reported_problems = [product_data['reported_problems']]
                    elif isinstance(product_data['reported_problems'], list):
                        reported_problems = product_data['reported_problems']
                
                estimated_cost = None
                if product_data.get('estimated_cost'):
                    try:
                        estimated_cost = Decimal(str(product_data['estimated_cost']))
                    except (ValueError, TypeError):
                        raise ValueError('Invalid estimated cost format')
                
                advance_paid = None
                if product_data.get('advance_paid'):
                    try:
                        advance_paid = Decimal(str(product_data['advance_paid']))
                    except (ValueError, TypeError):
                        raise ValueError('Invalid advance paid format')
                
                if is_existing_product and existing_product:
                    existing_product.product_type = product_data['product_type'].strip()
                    existing_product.brand = product_data['brand'].strip()
                    existing_product.model_name = product_data.get('model_name', '').strip()
                    existing_product.model_number = product_data.get('model_number', '').strip()
                    existing_product.serial_number_1 = serial_number_1
                    existing_product.serial_number_2 = product_data.get('serial_number_2', '').strip()
                    existing_product.color = product_data.get('color', '').strip()
                    existing_product.configuration = product_data.get('configuration', '').strip()
                    existing_product.password_info = product_data.get('password_info', '').strip()
                    existing_product.status = product_data.get('status', existing_product.status)
                    existing_product.reported_problems = reported_problems
                    existing_product.problem_description = product_data.get('problem_description', '').strip()
                    existing_product.product_condition = product_data.get('product_condition', '').strip()
                    existing_product.estimated_cost = estimated_cost
                    existing_product.advance_paid = advance_paid
                    existing_product.branch = branch
                    existing_product.updated_by = created_by
                    existing_product.updated_at = datetime.now()
                    existing_product.save()
                    product = existing_product
                else:
                    product = ProductInformations.objects.create(
                        product_type=product_data['product_type'].strip(),
                        brand=product_data['brand'].strip(),
                        model_name=product_data.get('model_name', '').strip(),
                        model_number=product_data.get('model_number', '').strip(),
                        serial_number_1=serial_number_1,
                        serial_number_2=product_data.get('serial_number_2', '').strip(),
                        color=product_data.get('color', '').strip(),
                        configuration=product_data.get('configuration', '').strip(),
                        password_info=product_data.get('password_info', '').strip(),
                        status=product_data.get('status', 'non_warranty'),
                        reported_problems=reported_problems,
                        problem_description=product_data.get('problem_description', '').strip(),
                        product_condition=product_data.get('product_condition', '').strip(),
                        estimated_cost=estimated_cost,
                        advance_paid=advance_paid,
                        customer=customer,
                        branch=branch,
                        created_by=created_by
                    )

                assignee_id = job_sheet_data.get('assignee_id')
                assignee = None
                
                if assignee_id:
                    try:
                        assignee = User.objects.get(id=assignee_id)
                    except User.DoesNotExist:
                        assignee = request.user
                else:
                    assignee = request.user
                
                expected_completion_date = None
                if job_sheet_data.get('expected_completion_date'):
                    try:
                        expected_completion_date = datetime.strptime(
                            job_sheet_data['expected_completion_date'], '%Y-%m-%d'
                        ).date()
                    except ValueError:
                        raise ValueError('Invalid expected completion date format. Use YYYY-MM-DD')
                
                job_sheet = JobSheet.objects.create(
                    customer=customer,
                    product=product,
                    branch=branch,
                    service_type=job_sheet_data.get('service_type', 'carry_in'),
                    current_assignee=assignee,
                    current_status=job_sheet_data.get('current_status', 'OPEN'),
                    expected_completion_date=expected_completion_date,
                    send_notifications=job_sheet_data.get('send_notifications', False),
                    created_by=created_by,
                    is_active=True
                )
                
                remarks = job_sheet_data.get('remarks', '').strip()
                if not remarks:
                    if product_action == 'existing_product_updated':
                        remarks = f"Existing product updated and new job sheet created"
                    else:
                        remarks = f"New product added and job sheet created"
                
                JobSheetHistory.objects.create(
                    job_sheet=job_sheet,
                    action_by=created_by,
                    assignee=assignee,
                    status=job_sheet.current_status,
                    remarks=remarks,
                    sms_sent_to_assignee=job_sheet_data.get('send_assignee_sms', False),
                    sms_sent_to_customer=job_sheet_data.get('send_customer_sms', False)
                )
                
                created_received_items = []
                if received_items_data and isinstance(received_items_data, list):
                    for item_data in received_items_data:
                        if item_data.get('item_name'):
                            received_item = ReceivedItems.objects.create(
                                job_sheet=job_sheet,
                                item_name=item_data['item_name'].strip(),
                                reference_number=item_data.get('reference_number', '').strip()
                            )
                            created_received_items.append({
                                'id': received_item.id,
                                'item_name': received_item.item_name,
                                'reference_number': received_item.reference_number
                            })
                
                total_products_for_customer = ProductInformations.objects.filter(
                    customer=customer
                ).count()
                
                response_data = {
                    'status': 'success',
                    'message': f'Product {"updated" if product_action == "existing_product_updated" else "added"} successfully. JobSheet #{job_sheet.job_sheet_number} created.',
                    'job_summary': {
                        'job_sheet_number': job_sheet.job_sheet_number,
                        'customer_action': 'existing_customer_used',
                        'product_action': product_action,
                        'total_received_items': len(created_received_items),
                        'customer_total_products': total_products_for_customer,
                        'created_at': job_sheet.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                        'created_by': created_by.username,
                        'note': f'Product {"updated" if product_action == "existing_product_updated" else "added"} to existing customer'
                    },
                    'customer': {
                        'id': customer.id,
                        'first_name': customer.first_name,
                        'last_name': customer.last_name,
                        'mobile_number': customer.mobile_number,
                        'email': customer.email_id,
                        'address': customer.address1,
                        'is_new_record': False
                    },
                    'product': {
                        'id': product.id,
                        'product_type': product.product_type,
                        'brand': product.brand,
                        'model_name': product.model_name,
                        'model_number': product.model_number,
                        'serial_number_1': product.serial_number_1 if product.serial_number_1 else None,
                        'serial_number_2': product.serial_number_2 if product.serial_number_2 else None,
                        'color': product.color,
                        'configuration': product.configuration,
                        'password_info': product.password_info,
                        'status': product.status,
                        'reported_problems': product.reported_problems,
                        'problem_description': product.problem_description,
                        'product_condition': product.product_condition,
                        'estimated_cost': str(product.estimated_cost) if product.estimated_cost else None,
                        'advance_paid': str(product.advance_paid) if product.advance_paid else None,
                        'action': product_action,
                        'duplicate_serial_check': {
                            'existing_products_with_same_serial': existing_products_count,
                            'note': f'Product {product_action}. Duplicate serial check: {existing_products_count} other product(s) found with same serial number.' if serial_number_1 else 'No serial number provided for duplicate check.'
                        }
                    },
                    'job_sheet': {
                        'id': job_sheet.id,
                        'job_sheet_number': job_sheet.job_sheet_number,
                        'service_type': job_sheet.service_type,
                        'job_sheet_date': job_sheet.job_sheet_date.strftime('%Y-%m-%d'),
                        'expected_completion_date': job_sheet.expected_completion_date.strftime('%Y-%m-%d') if job_sheet.expected_completion_date else None,
                        'send_notifications': job_sheet.send_notifications,
                        'is_active': job_sheet.is_active,
                        'current_status': job_sheet.current_status,
                        'current_assignee_id': job_sheet.current_assignee.id if job_sheet.current_assignee else None,
                        'current_assignee_name': job_sheet.current_assignee.get_full_name() if job_sheet.current_assignee else None
                    },
                    'received_items': created_received_items
                }
                
                return JsonResponse(response_data, status=201)
                
        except ValueError as ve:
            return JsonResponse({
                'status': 'error',
                'message': f'Validation error: {str(ve)}'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': f'Failed to process product: {str(e)}'
            }, status=500)
    
    else:
        return JsonResponse({
            'status': 'error',
            'message': 'Only POST method is allowed'
        }, status=405)





@csrf_exempt
@login_required
def get_customer_product_data_post_api(request):
    """
    POST API: Fetch customer data, and optionally product and job sheet
    - If only customer_id: returns customer info
    - If both customer_id and product_id: returns customer, product, and job sheet
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            customer_id = data.get('customer_id')
            product_id = data.get('product_id')
            
            if not customer_id:
                return JsonResponse({
                    'status': 'error',
                    'message': 'customer_id is required'
                }, status=400)
            
            customer = CustomerInformations.objects.filter(id=customer_id, is_active=True).first()
            if not customer:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Customer not found'
                }, status=404)
            
            customer_data = {
                'id': customer.id,
                'surname':f"{customer.surname}",
                'first_name': f"{customer.first_name}",
                "last_name": f"{customer.last_name}",
                'phone': customer.mobile_number,
                "alternate_mobile": customer.alternate_mobile_number,
                'email': customer.email_id,
                "address1": customer.address1,
                "address2": customer.address2,
                "gstin": customer.gstin
            }
            
            response = {
                'status': 'success',
                'customer': customer_data
            }
            
            if product_id:
                product = ProductInformations.objects.filter(id=product_id, customer_id=customer_id).first()
                if not product:
                    return JsonResponse({
                        'status': 'error',
                        'message': 'Product not found for this customer'
                    }, status=404)
                
                job_sheet = JobSheet.objects.filter(product=product).order_by('-created_at').first()
                
                response['product'] = {
                    'id': product.id,
                    'type': product.product_type,
                    'brand': product.brand,
                    'model_name': product.model_name,
                    "model_number": product.model_number,
                    'serial': product.serial_number_1,
                    'color':product.color,
                    'configuration':product.configuration,
                    'password_info':product.password_info,
                    'serial_number_1':product.serial_number_1,
                    'serial_number_2':product.serial_number_2,
                    'warranty_reference':product.warranty_reference,
                    'status': product.status
                }
                
                response['job_sheet'] = {
                    'id': job_sheet.id if job_sheet else None,
                    'job_sheet_number': job_sheet.job_sheet_number if job_sheet else None,
                    'service_type': job_sheet.service_type if job_sheet else None,
                    'job_sheet_date': job_sheet.job_sheet_date.strftime('%Y-%m-%d') if job_sheet and job_sheet.job_sheet_date else None,
                    'is_active': bool(job_sheet.is_active) if job_sheet else None
                } if job_sheet else None
            
            return JsonResponse(response)
            
        except json.JSONDecodeError:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid JSON format'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)
    
    return JsonResponse({
        'status': 'error',
        'message': 'Only POST method allowed'
    }, status=405)




@csrf_exempt
@login_required
def get_all_products_api(request):
    """
    GET API: Fetch only reported problems from all products
    Returns: List of all reported problems (unique)
    """
    if request.method == 'GET':
        try:
            products = ProductInformations.objects.all()
            all_problems = [] 
            for product in products:
                if product.reported_problems:
                    problems = product.reported_problems
                    if isinstance(problems, list):
                        all_problems.extend(problems)
                    elif isinstance(problems, str):
                        if problems:
                            problems_list = [p.strip() for p in problems.split(',') if p.strip()]
                            all_problems.extend(problems_list)
            unique_problems = sorted(set(filter(None, all_problems)))
            
            return JsonResponse({
                'status': 'success',
                'count': len(unique_problems),
                'reported_problems': unique_problems
            })
            
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)
    
    return JsonResponse({
        'status': 'error',
        'message': 'Only GET method allowed'
    }, status=405)