# from celery import shared_task 
# from django.core.mail import EmailMultiAlternatives
# from django.utils.html import strip_tags
# from django.conf import settings
# import logging

# logger = logging.getLogger(__name__)

# @shared_task(bind=True, max_retries=3, default_retry_delay=60)
# def send_jobsheet_email_task(self, job_sheet_id, customer_id, send_notification=False, request_data=None):
#     """
#     Celery task to send job sheet email
#     """
#     from .models import JobSheet, CustomerInformations
    
#     try:
#         job_sheet = JobSheet.objects.get(id=job_sheet_id)
#         customer = CustomerInformations.objects.get(id=customer_id)
#         result = call_email_api_directly(job_sheet, customer, request_data, send_notification)
#         return result
        
#     except Exception as e:
#         logger.error(f"Email task failed: {str(e)}")
#         import traceback
#         traceback.print_exc()
#         return {"success": False, "error": str(e)}




# def call_email_api_directly(job_sheet, customer, request_data, send_notification=False):
#     """Send email notification to customer for new service job"""
    
#     if send_notification == True or send_notification == 1:
#         print(f"DEBUG: SKIPPING email because send_notification = {send_notification}")
#         return {
#             'success': True,
#             'message': 'Email skipped as send_notification is True/1',
#             'skipped': True
#         }
    
#     print(f"DEBUG: SENDING email because send_notification = {send_notification}")
    
#     try:
#         branch_id = job_sheet.branch.id if job_sheet.branch else ""
        
#         base_url = "https://demo.boseservicecenter.co.in"
#         if request_data and 'build_absolute_uri' in request_data:
#             base_url = request_data.get('build_absolute_uri', '').rstrip('/')
        
#         if hasattr(job_sheet, 'current_status') and job_sheet.current_status:
#             current_status_lower = job_sheet.current_status.lower()
#             if current_status_lower == "open" or current_status_lower == "closed" or current_status_lower == "rwr":
#                 job_link = f"{base_url}/jobsheet_create_page_mail?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
#             elif current_status_lower == "delivered":
#                 job_link = f"{base_url}/delivered_jobsheet_print?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
#             else:
#                 job_link = f"{base_url}/jobsheet_create_page_mail?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
#         else:
#             job_link = f"{base_url}/jobsheet_create_page_mail?branch_id={branch_id}&jobsheet_id={job_sheet.id}"

#         customer_name = f"{customer.first_name} {customer.last_name}"
#         branch = job_sheet.branch
#         branch_name = branch.name if branch else ""
#         branch_address = branch.address if branch else ""
#         branch_phone = branch.contact_no if branch else ""
#         branch_email = branch.email if branch else ""

#         contact_html = ""
#         if branch_phone:
#             contact_html += f"<br>Ph: {branch_phone}"
#         if branch_email:
#             contact_html += f"<br>Email: <a href='mailto:{branch_email}'>{branch_email}</a>"

#         formatted_address = branch_address.replace(",", ",") if branch_address else ""

#         html_content = f"""
#                 <!DOCTYPE html>
#                 <html>
#                 <body style="margin:0; padding:30px 0; background-color:#f2f2f2; font-family: Arial, sans-serif;">

#                 <table width="100%" cellpadding="0" cellspacing="0" border="0">
#                 <tr>
#                 <td align="center">

#                 <table width="600" cellpadding="0" cellspacing="0" border="0" style="background:#f2f2f2;">
#                     <tr>
#                     <td align="center" style="padding:10px 0;">
#                         <img src="https://demo.boseservicecenter.co.in/static/images/klickit-logo-b.jpg" alt="Logo" width="100" style="display:block;">
#                     </td>
#                     </tr>
#                 </table>

#                 <table width="600" cellpadding="0" cellspacing="0" border="0" 
#                         style="background:#ffffff; border-radius:6px; border-top:3px solid #1ba0c4;">
                    
#                     <tr>
#                     <td style="padding:20px;">

#                     <p style="font-size:18px; margin:0 0 10px 0;">
#                     <strong>Hi {customer_name},</strong>
#                     </p>

#                     <p style="color:#555; margin:0 0 20px 0;">
#                     Thank you for reporting your product for service. Please find your job sheets below.
#                     </p>

#                     <table width="100%" cellpadding="0" cellspacing="0" border="0">
#                     <tr>
#                         <td align="center" style="padding:20px 0;">
                        
#                         <table cellpadding="0" cellspacing="0" border="0">
#                             <tr>
#                             <td bgcolor="#2ca5b8" style="padding:12px 25px; border-radius:5px;">
#                                 <a href="{job_link}" 
#                                 style="color:#ffffff; text-decoration:none; font-weight:bold; letter-spacing:1px; display:inline-block;">
#                                 JOBSHEET
#                                 </a>
#                             </td>
#                             </tr>
#                         </table>

#                         </td>
#                     </tr>
#                     </table>

#                     <hr style="border:none; border-top:1px solid #ddd; margin:20px 0;">

#                     <p style="color:#555; margin:0 0 10px 0;">
#                     If the button above doesn't work, paste the below link into your browser.
#                     </p>

#                     <p style="margin:0 0 20px 0;">
#                     <a href="{job_link}" style="color:#1a73e8; word-break:break-all;">
#                         {job_link}
#                     </a>
#                     </p>

#                     <p style="font-size:14px; margin: 20px 0 5px 0;">Thank you,</p>

#                     <p style="font-size:12px; color:#000; line-height:18px; margin:0;">
#                     <strong>{branch_name}</strong><br>
#                     {formatted_address}<br>
#                     {contact_html}
#                     </p>

#                     </td>
#                     </tr>

#                 </table>

#                 </td>
#                 </tr>
#                 </table>

#                 </body>
#                 </html>
#                 """

#         text_content = strip_tags(html_content)

#         email = EmailMultiAlternatives(
#             subject=f"My Your device reported to service, JSno. {job_sheet.job_sheet_number}",
#             body=text_content,
#             from_email=settings.DEFAULT_FROM_EMAIL, 
#             to=[customer.email_id], 
#         )
#         email.attach_alternative(html_content, "text/html")
#         email.send()

#         print(f"DEBUG: Email sent successfully to {customer.email_id}")
        
#         return {
#             "success": True,
#             "message": f"Email sent to {customer.email_id}",
#             "customer_email": customer.email_id,
#         }

#     except Exception as e:
#         print(f"EMAIL ERROR: {str(e)}")
#         import traceback
#         traceback.print_exc()
#         return {"success": False, "error": str(e)}


from celery import shared_task 
from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags
from django.conf import settings
from django.db import transaction
import logging
import time



logger = logging.getLogger(__name__)



@shared_task(bind=True, max_retries=5, default_retry_delay=2)
def send_jobsheet_email_task(self, job_sheet_id, customer_id, send_notification=False, request_data=None):
    """
    Celery task to send job sheet email
    Triggers when send_notification = False or 0
    """
    from .models import JobSheet, CustomerInformations
    
    logger.info(f"Open email task started for job_sheet_id={job_sheet_id}, send_notification={send_notification}")
    try:
        time.sleep(0.5)  
        
        job_sheet = JobSheet.objects.get(id=job_sheet_id)
        customer = CustomerInformations.objects.get(id=customer_id)
        
        result = call_email_api_directly(job_sheet, customer, request_data, send_notification)
        return result
        
    except JobSheet.DoesNotExist:
        logger.warning(f"JobSheet {job_sheet_id} not found, retrying... (attempt {self.request.retries + 1}/{self.max_retries})")
        raise self.retry(exc=Exception(f"JobSheet {job_sheet_id} does not exist"), countdown=2 ** self.request.retries)
        
    except CustomerInformations.DoesNotExist:
        logger.warning(f"Customer {customer_id} not found, retrying... (attempt {self.request.retries + 1}/{self.max_retries})")
        raise self.retry(exc=Exception(f"Customer {customer_id} does not exist"), countdown=2 ** self.request.retries)
        
    except Exception as e:
        logger.error(f"Open email task failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying open email task... (attempt {self.request.retries + 1}/{self.max_retries})")
            raise self.retry(exc=e, countdown=2 ** self.request.retries)
        return {"success": False, "error": str(e)}


def call_email_api_directly(job_sheet, customer, request_data, send_notification=False):
    """Send email notification to customer for new service job"""
    
    if send_notification == True or send_notification == 1:
        logger.info(f"SKIPPING open email because send_notification = {send_notification}")
        return {
            'success': True,
            'message': 'Email skipped as send_notification is True/1',
            'skipped': True
        }
    
    logger.info(f"SENDING open email because send_notification = {send_notification}")
    
    try:
        branch_id = job_sheet.branch.id if job_sheet.branch else ""
        
        base_url = "https://demo.boseservicecenter.co.in"
        if request_data and 'build_absolute_uri' in request_data:
            base_url = request_data.get('build_absolute_uri', '').rstrip('/')
        
        if hasattr(job_sheet, 'current_status') and job_sheet.current_status:
            current_status_lower = job_sheet.current_status.lower()
            if current_status_lower == "open" or current_status_lower == "closed" or current_status_lower == "rwr":
                job_link = f"{base_url}/jobsheet_create_page_mail?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
            elif current_status_lower == "delivered":
                job_link = f"{base_url}/delivered_jobsheet_print?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
            else:
                job_link = f"{base_url}/jobsheet_create_page_mail?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
        else:
            job_link = f"{base_url}/jobsheet_create_page_mail?branch_id={branch_id}&jobsheet_id={job_sheet.id}"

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

        formatted_address = branch_address.replace(",", ",") if branch_address else ""

        html_content = f"""
                <!DOCTYPE html>
                <html>
                <body style="margin:0; padding:30px 0; background-color:#f2f2f2; font-family: Arial, sans-serif;">

                <table width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                <td align="center">

                <table width="600" cellpadding="0" cellspacing="0" border="0" style="background:#f2f2f2;">
                    <tr>
                    <td align="center" style="padding:10px 0;">
                        <img src="https://demo.boseservicecenter.co.in/static/images/klickit-logo-b.jpg" alt="Logo" width="100" style="display:block;">
                    </td>
                    </tr>
                </table>

                <table width="600" cellpadding="0" cellspacing="0" border="0" 
                        style="background:#ffffff; border-radius:6px; border-top:3px solid #1ba0c4;">
                    
                    <tr>
                    <td style="padding:20px;">

                    <p style="font-size:18px; margin:0 0 10px 0;">
                    <strong>Hi {customer_name},</strong>
                    </p>

                    <p style="color:#555; margin:0 0 20px 0;">
                    Thank you for reporting your product for service. Please find your job sheets below.
                    </p>

                    <table width="100%" cellpadding="0" cellspacing="0" border="0">
                    <tr>
                        <td align="center" style="padding:20px 0;">
                        
                        <table cellpadding="0" cellspacing="0" border="0">
                            <tr>
                            <td bgcolor="#2ca5b8" style="padding:12px 25px; border-radius:5px;">
                                <a href="{job_link}" 
                                style="color:#ffffff; text-decoration:none; font-weight:bold; letter-spacing:1px; display:inline-block;">
                                JOBSHEET
                                </a>
                            </td>
                            </tr>
                        </table>

                        </td>
                    </tr>
                    </table>

                    <hr style="border:none; border-top:1px solid #ddd; margin:20px 0;">

                    <p style="color:#555; margin:0 0 10px 0;">
                    If the button above doesn't work, paste the below link into your browser.
                    </p>

                    <p style="margin:0 0 20px 0;">
                    <a href="{job_link}" style="color:#1a73e8; word-break:break-all;">
                        {job_link}
                    </a>
                    </p>

                    <p style="font-size:14px; margin: 20px 0 5px 0;">Thank you,</p>

                    <p style="font-size:12px; color:#000; line-height:18px; margin:0;">
                    <strong>{branch_name}</strong><br>
                    {formatted_address}<br>
                    {contact_html}
                    </p>

                    </td>
                    </tr>
                </table>

                <tr>
                </tr>
                </table>

                </body>
                </html>
            """

        text_content = strip_tags(html_content)

        email = EmailMultiAlternatives(
            subject=f"My Your device reported to service, JSno. {job_sheet.job_sheet_number}",
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL, 
            to=[customer.email_id], 
        )
        email.attach_alternative(html_content, "text/html")
        email.send()

        logger.info(f"Open email sent successfully to {customer.email_id}")
        
        return {
            "success": True,
            "message": f"Open email sent to {customer.email_id}",
            "customer_email": customer.email_id,
        }

    except Exception as e:
        logger.error(f"EMAIL ERROR in open email: {str(e)}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}




@shared_task(bind=True, max_retries=5, default_retry_delay=2)
def closed_jobsheet_email_task(self, job_sheet_id, customer_id, send_notification=False, request_data=None):
    """
    Celery task to send closed job sheet email
    Triggers when send_notification = False or 0
    """
    from .models import JobSheet, CustomerInformations
    
    logger.info(f"Closed email task started for job_sheet_id={job_sheet_id}, send_notification={send_notification}")
    
    try:
        time.sleep(0.5)
        
        job_sheet = JobSheet.objects.get(id=job_sheet_id)
        customer = CustomerInformations.objects.get(id=customer_id)
        
        result = closed_email_api_trigger(job_sheet, customer, request_data, send_notification)
        return result
        
    except JobSheet.DoesNotExist:
        logger.warning(f"JobSheet {job_sheet_id} not found for closed email, retrying... (attempt {self.request.retries + 1}/{self.max_retries})")
        raise self.retry(exc=Exception(f"JobSheet {job_sheet_id} does not exist"), countdown=2 ** self.request.retries)
        
    except CustomerInformations.DoesNotExist:
        logger.warning(f"Customer {customer_id} not found for closed email, retrying... (attempt {self.request.retries + 1}/{self.max_retries})")
        raise self.retry(exc=Exception(f"Customer {customer_id} does not exist"), countdown=2 ** self.request.retries)
        
    except Exception as e:
        logger.error(f"Closed email task failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying closed email task... (attempt {self.request.retries + 1}/{self.max_retries})")
            raise self.retry(exc=e, countdown=2 ** self.request.retries)
        
        return {"success": False, "error": str(e)}





def closed_email_api_trigger(job_sheet, customer, request_data, send_notification=False):
    """Send email notifications for closed service job - ONLY to customer"""
    
    logger.info(f"closed_email_api_trigger called with send_notification={send_notification}")
    
    if send_notification == True or send_notification == 1:
        logger.info(f"SKIPPING closed email because send_notification = {send_notification}")
        return {
            'success': True,
            'message': 'Closed email skipped as send_notification is True/1',
            'skipped': True
        }
    
    logger.info(f"SENDING closed email because send_notification = {send_notification}")
    
    try:
        branch_id = job_sheet.branch.id if job_sheet.branch else ""
        
        base_url = "https://demo.boseservicecenter.co.in"
        if request_data and 'build_absolute_uri' in request_data:
            base_url = request_data.get('build_absolute_uri', '').rstrip('/')
        
        if hasattr(job_sheet, 'current_status') and job_sheet.current_status:
            current_status_lower = job_sheet.current_status.lower()
            if current_status_lower == "open" or current_status_lower == "closed" or current_status_lower == "rwr":
                job_link = f"{base_url}/jobsheet_create_page_mail?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
            elif current_status_lower == "delivered":
                job_link = f"{base_url}/delivered_jobsheet_print?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
            else:
                job_link = f"{base_url}/jobsheet_create_page_mail?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
        else:
            job_link = f"{base_url}/jobsheet_create_page_mail?branch_id={branch_id}&jobsheet_id={job_sheet.id}"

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

        formatted_address = branch_address.replace(",", ",") if branch_address else ""

        html_content = f"""
                <!DOCTYPE html>
                <html>
                <body style="margin:0; padding:30px 0; background-color:#f2f2f2; font-family: Arial, sans-serif;">

                    <table width="100%" cellpadding="0" cellspacing="0" border="0">
                    <tr>
                    <td align="center">

                    <table width="600" cellpadding="0" cellspacing="0" border="0" style="background:#f2f2f2;">
                        <tr>
                        <td align="center" style="padding:10px 0;">
                            <img src="https://demo.boseservicecenter.co.in/static/images/klickit-logo-b.jpg" alt="Logo" width="100" style="display:block;">
                        </td>
                        </tr>
                    </table>

                    <table width="600" cellpadding="0" cellspacing="0" border="0" 
                            style="background:#ffffff; border-radius:6px; border-top:3px solid #1ba0c4;">
                        
                        <tr>
                        <td style="padding:20px;">

                        <p style="font-size:18px; margin:0 0 10px 0;">
                        <strong>Hi {customer_name},</strong>
                        </p>

                        <p style="color:#555; margin:0 0 20px 0;">
                        The service of reported device is complete and ready for delivery.
                        </p>

                        <table width="100%" cellpadding="0" cellspacing="0" border="0">
                        <tr>
                            <td align="center" style="padding:20px 0;">
                            
                            <table cellpadding="0" cellspacing="0" border="0">
                                <tr>
                                <td bgcolor="#2ca5b8" style="padding:12px 25px; border-radius:5px;">
                                    <a href="{job_link}" 
                                    style="color:#ffffff; text-decoration:none; font-weight:bold; letter-spacing:1px; display:inline-block;">
                                    REPORT
                                    </a>
                                </td>
                                </tr>
                            </table>

                            </td>
                        </tr>
                        </table>

                        <hr style="border:none; border-top:1px solid #ddd; margin:20px 0;">

                        <p style="color:#555; margin:0 0 10px 0;">
                        If the button above doesn't work, paste the below link into your browser.
                        </p>

                        <p style="margin:0 0 20px 0;">
                        <a href="{job_link}" style="color:#1a73e8; word-break:break-all;">
                            {job_link}
                        </a>
                        </p>

                        <p style="font-size:14px; margin: 20px 0 5px 0;">Thank you,</p>

                        <p style="font-size:12px; color:#000; line-height:18px; margin:0;">
                        <strong>{branch_name}</strong><br>
                        {formatted_address}<br>
                        {contact_html}
                        </p>

                        </td>
                        </tr>
                    </table>

                        <tr>
                    </tr>
                </table>

                </body>
            </html>
            """
            

        text_content = strip_tags(html_content)

        email = EmailMultiAlternatives(
            subject=f"Service completion and device ready for delivery, JSno. {job_sheet.job_sheet_number}",
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL, 
            to=[customer.email_id],
        )
        email.attach_alternative(html_content, "text/html")
        email.send()

        logger.info(f"Closed email sent successfully to {customer.email_id}")

        return {
            "success": True,
            "message": f"Closed email sent to {customer.email_id}",
            "customer_email": customer.email_id
        }

    except Exception as e:
        logger.error(f"EMAIL ERROR in closed_email_api_trigger: {str(e)}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}




@shared_task(bind=True, max_retries=5, default_retry_delay=2)
def return_without_repaired_email_task(self, job_sheet_id, customer_id, send_notification=False, request_data=None):
    """
    Celery task to send return without repair (RWR) email
    Triggers when send_notification = False or 0
    """
    from .models import JobSheet, CustomerInformations
    
    logger.info(f"RWR email task started for job_sheet_id={job_sheet_id}, send_notification={send_notification}")
    
    try:
        time.sleep(0.5)
        
        job_sheet = JobSheet.objects.get(id=job_sheet_id)
        customer = CustomerInformations.objects.get(id=customer_id)
        
        result = return_without_repaired(job_sheet, customer, request_data, send_notification)
        return result
        
    except JobSheet.DoesNotExist:
        logger.warning(f"JobSheet {job_sheet_id} not found for RWR email, retrying... (attempt {self.request.retries + 1}/{self.max_retries})")
        raise self.retry(exc=Exception(f"JobSheet {job_sheet_id} does not exist"), countdown=2 ** self.request.retries)
        
    except CustomerInformations.DoesNotExist:
        logger.warning(f"Customer {customer_id} not found for RWR email, retrying... (attempt {self.request.retries + 1}/{self.max_retries})")
        raise self.retry(exc=Exception(f"Customer {customer_id} does not exist"), countdown=2 ** self.request.retries)
        
    except Exception as e:
        logger.error(f"RWR email task failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying RWR email task... (attempt {self.request.retries + 1}/{self.max_retries})")
            raise self.retry(exc=e, countdown=2 ** self.request.retries)
        
        return {"success": False, "error": str(e)}




def return_without_repaired(job_sheet, customer, request_data, send_notification=False):
    """Send email notification for return without repair - ONLY to customer"""
    
    logger.info(f"return_without_repaired called with send_notification={send_notification}")
    
    if send_notification == True or send_notification == 1:
        logger.info(f"SKIPPING RWR email because send_notification = {send_notification}")
        return {
            'success': True,
            'message': 'RWR email skipped as send_notification is True/1',
            'skipped': True
        }
    
    logger.info(f"SENDING RWR email because send_notification = {send_notification}")
    try:
        branch_id = job_sheet.branch.id if job_sheet.branch else ""
        
        base_url = "https://demo.boseservicecenter.co.in"
        if request_data and 'build_absolute_uri' in request_data:
            base_url = request_data.get('build_absolute_uri', '').rstrip('/')
        
        job_link = f"{base_url}/jobsheet_create_page_mail?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
        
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

        formatted_address = branch_address.replace(",", ",") if branch_address else ""

        html_content = f"""
                <!DOCTYPE html>
                <html>
                <body style="margin:0; padding:30px 0; background-color:#f2f2f2; font-family: Arial, sans-serif;">

                <table width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                    <td align="center">

                    <table width="600" cellpadding="0" cellspacing="0" border="0" style="background:#f2f2f2;">
                        <tr>
                        <td align="center" style="padding:10px 0;">
                            <img src="https://demo.boseservicecenter.co.in/static/images/klickit-logo-b.jpg" alt="Logo" width="100" style="display:block;">
                        </td>
                        </tr>
                    </table>

                    <table width="600" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff; border-radius:6px; border-top:3px solid #1ba0c4;">
                        
                        <tr>
                        <td style="padding:20px;">
                
                            <p style="font-size:18px; margin:0 0 10px 0;">
                            <strong>Hi {customer_name},</strong>
                            </p>

                            <p style="color:#555; margin:0 0 20px 0;">
                            The reported device for service is moved to return without repair (RWR).<br>
                            Requested you to collect it at earliest.
                            </p>

                            <table width="100%" cellpadding="0" cellspacing="0" border="0">
                            <tr>
                                <td align="center" style="padding:20px 0;">
                                
                                <table cellpadding="0" cellspacing="0" border="0">
                                    <tr>
                                    <td bgcolor="#2ca5b8" style="padding:12px 25px; border-radius:5px;">
                                        <a href="{job_link}" 
                                        style="color:#ffffff; text-decoration:none; font-weight:bold; letter-spacing:1px; display:inline-block;">
                                        REPORT
                                        </a>
                                    </td>
                                    </tr>
                                </table>

                                <tr>
                            </tr>
                            </table>

                            <hr style="border:none; border-top:1px solid #ddd; margin:20px 0;">

                            <p style="color:#555; margin:0 0 10px 0;">
                            If the button above doesn't work, paste the below link into your browser.
                            </p>

                            <p style="margin:0 0 20px 0;">
                            <a href="{job_link}" style="color:#1a73e8; word-break:break-all;">
                                {job_link}
                            </a>
                            </p>

                            <p style="font-size:14px; margin: 20px 0 5px 0;">Thank you,</p>

                            <p style="font-size:12px; color:#000; line-height:18px; margin:0;">
                            <strong>{branch_name}</strong><br>
                            {formatted_address}<br>
                            {contact_html}
                            </p>

                        </td>
                        </tr>
                    </table>

                    <tr>
                </tr>
                </table>

                </body>
                </html>
            """

        text_content = strip_tags(html_content)

        email = EmailMultiAlternatives(
            subject=f"Job Sheet Update - Return Without Repair - #{job_sheet.job_sheet_number}",
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL, 
            to=[customer.email_id],
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        logger.info(f"RWR email sent successfully to {customer.email_id}")
        return {
            "success": True,
            "message": f"Return without repair email sent to {customer.email_id}",
            "customer_email": customer.email_id
        }

    except Exception as e:
        logger.error(f"EMAIL ERROR in return_without_repaired: {str(e)}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}

# <========================================for quotation trigger email=======================================>





@shared_task(bind=True, max_retries=3, default_retry_delay=5)
def send_quotation_approval_email_task(self, quotation_id, jobsheet_id, customer_id, request_data=None):
    """
    Celery task to send quotation approval email to customer
    """
    from myapp.models import Quotation, JobSheet, CustomerInformations
    
    logger.info(f"Quotation approval email task started for quotation_id={quotation_id}, jobsheet_id={jobsheet_id}")
    
    try:
        time.sleep(0.5)
        
        quotation = Quotation.objects.select_related('jobsheet__customer', 'jobsheet__branch').get(id=quotation_id)
        jobsheet = JobSheet.objects.select_related('customer', 'branch').get(id=jobsheet_id)
        customer = CustomerInformations.objects.get(id=customer_id)
        
        base_url = "https://demo.boseservicecenter.co.in"
        if request_data and 'build_absolute_uri' in request_data:
            base_url = request_data.get('build_absolute_uri', '').rstrip('/')
        
        quotation_link = f"{base_url}/quotation_send_email_phase1?quotation_id={quotation.id}&jobsheet_id={jobsheet.id}&token={quotation.uuid}"

        branch = jobsheet.branch
        if branch:
            branch_name = branch.name if branch.name else "Dell Authorised Service Centre"
            
            full_address = branch.address if branch.address else ""
            if branch.city:
                full_address += f", {branch.city}"
            if branch.state:
                full_address += f", {branch.state}"
            if branch.pincode:
                full_address += f" - {branch.pincode}"
            if branch.country and branch.country != "India":
                full_address += f", {branch.country}"
            
            branch_contact_no = branch.contact_no if branch.contact_no else ""
            branch_additional_contact_no = branch.additional_contact_no if branch.additional_contact_no else ""
            branch_email = branch.email if branch.email else "info@dellsparesindia.com"
        else:
            branch_name = "Dell Authorised Service Centre"
            full_address = "504, 5th Floor, Morya Landmark - 1, Near Infinity Mall, Off Link Road, Andheri West, Mumbai - 400053"
            branch_contact_no = "02242939316"
            branch_additional_contact_no = ""
            branch_email = "info@dellsparesindia.com"
        
        def split_text_by_chars(text, chars_per_line):
            if not text:
                return ""
            words = text.split()
            lines = []
            current_line = ""
            for word in words:
                if len(current_line) + len(word) + 1 <= chars_per_line:
                    if current_line:
                        current_line += " " + word
                    else:
                        current_line = word
                else:
                    lines.append(current_line)
                    current_line = word
            if current_line:
                lines.append(current_line)
            return "<br>".join(lines)
        
        formatted_address = split_text_by_chars(full_address, 45)
        
        contact_numbers = []
        if branch_contact_no:
            contact_numbers.append(f"Tel: {branch_contact_no}")
        if branch_additional_contact_no:
            contact_numbers.append(f"Mobile: {branch_additional_contact_no}")
        
        contact_line = "<br>".join(contact_numbers) if contact_numbers else ""

        subject = "My KlickIT Solutions & Services request to approve the quotation"
        
        html_content = f"""
            <!DOCTYPE html>
            <html>
            <body style="margin:0; padding:0; background-color:#f4f4f4; font-family: Arial, sans-serif;">
                <table width="100%" cellpadding="0" cellspacing="0" border="0" style="padding:40px 0;">
                    <tr>
                        <td align="center">
                            <!-- Logo Section -->
                            <table width="600" cellpadding="0" cellspacing="0" border="0" style="background:#f2f2f2;">
                                <tr>
                                    <td align="center" style="padding:10px 0;">
                                        <img src="https://demo.boseservicecenter.co.in/static/images/klickit-logo.webp" alt="Dell" width="100" style="display:block;">
                                    </td>
                                </tr>
                            </table>

                            <table width="600" cellpadding="0" cellspacing="0" border="0" 
                                style="background:#ffffff; border-radius:6px; border-top:3px solid #1ba0c4;">
                                <tr>
                                    <td style="padding:20px;">
                                        <p style="font-weight:bold; font-size:16px; margin:0 0 15px 0;">Hi {customer.full_name},</p>
                                        <p style="font-size:14px; line-height:22px; margin:0 0 25px 0; color:#333;">
                                            Below is a link to the quotation for your service request. Please click on the button and approve the quote for us to proceed with the service/repair.
                                        </p>

                                        <!-- Centered Button -->
                                        <table width="100%" cellpadding="0" cellspacing="0" border="0">
                                            <tr>
                                                <td align="center" style="padding:20px 0;">
                                                    <table cellpadding="0" cellspacing="0" border="0">
                                                        <tr>
                                                            <td bgcolor="#2ca5b8" style="padding:12px 5px; border-radius:5px;">
                                                                <a href="{quotation_link}" target="_blank" 
                                                                    style="background-color:#2ca5b8; color:#ffffff; padding:12px 35px; text-decoration:none; border-radius:4px; font-weight:bold; font-size:14px; letter-spacing:1px;">
                                                                    QUOTATION
                                                                </a>
                                                            </td>
                                                        </tr>
                                                    </table>
                                                </td>
                                            </tr>
                                        </table>

                                        <!-- Divider -->
                                        <hr style="border:none; border-top:1px solid #ddd; margin:20px 0;">
                                        
                                        <p style="font-size:12px; color:#555; margin:0 0 10px 0;">
                                            If the button above doesn't work, paste the below link into your browser.
                                        </p>
                                        <p style="font-size:12px; color:#1a73e8; word-break:break-word; margin:0 0 20px 0;">
                                            <a href="{quotation_link}" style="color:#1a73e8;">{quotation_link}</a>
                                        </p>
                                        
                                        <p style="font-size:14px; margin: 20px 0 5px 0;">Thank you,</p>
                                        <p style="font-size:12px; color:#000; line-height:18px; font-weight:bold; margin:0;">
                                            {branch_name}<br>
                                            {formatted_address}<br>
                                            {contact_line}
                                            {f'<br>Email: <a href="mailto:{branch_email}" style="color:#1a73e8;">{branch_email}</a>' if branch_email else ''}
                                        </p>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                </table>
            </body>
            </html>
        """
        
        text_content = strip_tags(html_content)
        
        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[customer.email_id],
        )
        email.attach_alternative(html_content, "text/html")
        email.send(fail_silently=False)
        
        logger.info(f"Quotation approval email sent successfully to {customer.email_id} for quotation #{quotation.quotation_number}")
        
        return {
            "success": True,
            "message": f"Quotation approval email sent to {customer.email_id}",
            "customer_email": customer.email_id,
            "quotation_number": quotation.quotation_number
        }
        
    except Quotation.DoesNotExist:
        logger.warning(f"Quotation {quotation_id} not found for approval email, retrying... (attempt {self.request.retries + 1}/{self.max_retries})")
        raise self.retry(exc=Exception(f"Quotation {quotation_id} does not exist"), countdown=2 ** self.request.retries)
        
    except JobSheet.DoesNotExist:
        logger.warning(f"JobSheet {jobsheet_id} not found for quotation approval email, retrying... (attempt {self.request.retries + 1}/{self.max_retries})")
        raise self.retry(exc=Exception(f"JobSheet {jobsheet_id} does not exist"), countdown=2 ** self.request.retries)
        
    except CustomerInformations.DoesNotExist:
        logger.warning(f"Customer {customer_id} not found for quotation approval email, retrying... (attempt {self.request.retries + 1}/{self.max_retries})")
        raise self.retry(exc=Exception(f"Customer {customer_id} does not exist"), countdown=2 ** self.request.retries)
        
    except Exception as e:
        logger.error(f"Quotation approval email task failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying quotation approval email task... (attempt {self.request.retries + 1}/{self.max_retries})")
            raise self.retry(exc=e, countdown=2 ** self.request.retries)
        
        return {"success": False, "error": str(e), "message": "Failed to send quotation approval email after retries"}




# <===============================================for delivered trigger email===================================>





@shared_task(bind=True, max_retries=5, default_retry_delay=2)
def delivered_email_task(self, job_sheet_id, customer_id, dont_send_alerts=False, request_data=None):
    """
    Celery task to send delivered service email
    Triggers when dont_send_alerts = False or 0 (meaning send email)
    """
    from .models import JobSheet, CustomerInformations
    
    logger.info(f"Delivered email task started for job_sheet_id={job_sheet_id}, dont_send_alerts={dont_send_alerts}")
    
    try:
        time.sleep(0.5)
        
        job_sheet = JobSheet.objects.get(id=job_sheet_id)
        customer = CustomerInformations.objects.get(id=customer_id)
        
        result = delivered_email_api_trigger_async(job_sheet, customer, dont_send_alerts, request_data)
        return result
        
    except JobSheet.DoesNotExist:
        logger.warning(f"JobSheet {job_sheet_id} not found for delivered email, retrying... (attempt {self.request.retries + 1}/{self.max_retries})")
        raise self.retry(exc=Exception(f"JobSheet {job_sheet_id} does not exist"), countdown=2 ** self.request.retries)
        
    except CustomerInformations.DoesNotExist:
        logger.warning(f"Customer {customer_id} not found for delivered email, retrying... (attempt {self.request.retries + 1}/{self.max_retries})")
        raise self.retry(exc=Exception(f"Customer {customer_id} does not exist"), countdown=2 ** self.request.retries)
        
    except Exception as e:
        logger.error(f"Delivered email task failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying delivered email task... (attempt {self.request.retries + 1}/{self.max_retries})")
            raise self.retry(exc=e, countdown=2 ** self.request.retries)
        
        return {"success": False, "error": str(e)}




def delivered_email_api_trigger_async(job_sheet, customer, dont_send_alerts=False, request_data=None):
    """
    Async version of delivered_email_api_trigger for Celery task
    Send email notifications for delivered service job
    Email is sent ONLY to customer when dont_send_alerts = False (meaning send email)
    """
    import logging
    logger = logging.getLogger(__name__)
    
    logger.info(f"delivered_email_api_trigger_async called with dont_send_alerts={dont_send_alerts}")
    
    if dont_send_alerts:
        logger.info(f"SKIPPING delivered email because dont_send_alerts = {dont_send_alerts}")
        return {
            'success': True,
            'message': 'Email skipped as dont_send_alerts is True/1 (user disabled alerts)',
            'skipped': True
        }
    
    logger.info(f"SENDING delivered email because dont_send_alerts = {dont_send_alerts}")
    
    try:
        branch_id = job_sheet.branch.id if job_sheet.branch else ""
        
        base_url = "https://demo.boseservicecenter.co.in"
        if request_data and 'build_absolute_uri' in request_data:
            base_url = request_data.get('build_absolute_uri', '').rstrip('/')
        
        job_link = f"{base_url}/delivered_jobsheet_print?branch_id={branch_id}&jobsheet_id={job_sheet.id}"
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

        formatted_address = branch_address.replace(",", ",") if branch_address else ""

        html_content = f"""
                <!DOCTYPE html>
                <html>
                <body style="margin:0; padding:30px 0; background-color:#f2f2f2; font-family: Arial, sans-serif;">

                <table width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                    <td align="center">

                    <table width="600" cellpadding="0" cellspacing="0" border="0" style="background:#f2f2f2;">
                        <tr>
                        <td align="center" style="padding:10px 0;">
                            <img src="https://demo.boseservicecenter.co.in/static/images/klickit-logo-b.jpg" alt="Dell" width="100" style="display:block;">
                        </td>
                        </tr>
                    </table>

                    <table width="600" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff; border-radius:6px; border-top:3px solid #1ba0c4;">
                        
                        <tr>
                        <td style="padding:20px;">
                
                            <p style="font-size:18px; margin:0 0 10px 0;">
                            <strong>Hi {customer_name},</strong>
                            </p>

                            <p style="color:#555; margin:0 0 20px 0;">
                            The reported device is successfully delivered to you. Thank you for giving us an opportunity to serve. Write to us your feedback.
                            </p>

                            <table width="100%" cellpadding="0" cellspacing="0" border="0">
                            <tr>
                                <td align="center" style="padding:20px 0;">
                                
                                <table cellpadding="0" cellspacing="0" border="0">
                                    <tr>
                                    <td bgcolor="#2ca5b8" style="padding:12px 25px; border-radius:5px;">
                                        <a href="{job_link}" 
                                        style="color:#ffffff; text-decoration:none; font-weight:bold; letter-spacing:1px; display:inline-block;">
                                        INVOICE
                                        </a>
                                    </td>
                                    </tr>
                                </table>

                                </td>
                            </tr>
                            </table>

                            <hr style="border:none; border-top:1px solid #ddd; margin:20px 0;">

                            <p style="color:#555; margin:0 0 10px 0;">
                                If the button above doesn't work, paste the below link into your browser.
                            </p>

                            <p style="margin:0 0 20px 0;">
                            <a href="{job_link}" style="color:#1a73e8; word-break:break-all;">
                                {job_link}
                            </a>
                            </p>

                            <p style="font-size:14px; margin: 20px 0 5px 0;">Thank you,</p>

                            <p style="font-size:12px; color:#000; line-height:18px; margin:0;">
                            <strong>{branch_name}</strong><br>
                            {formatted_address}<br>
                            {contact_html}
                            </p>

                        </td>
                        </tr>
                    </table>

                    </td>
                </tr>
                </table>

                </body>
                </html>
            """

        from django.utils.html import strip_tags
        text_content = strip_tags(html_content)

        from django.core.mail import EmailMultiAlternatives
        from django.conf import settings

        email = EmailMultiAlternatives(
            subject=f"My Invoice and device delivery, JSno. {job_sheet.job_sheet_number}",
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL, 
            to=[customer.email_id],
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        logger.info(f"Delivered email sent successfully to {customer.email_id}")

        return {
            "success": True,
            "message": f"Delivered email sent to {customer.email_id}",
            "customer_email": customer.email_id,
        }

    except Exception as e:
        logger.error(f"EMAIL ERROR in delivered_email_api_trigger_async: {str(e)}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}