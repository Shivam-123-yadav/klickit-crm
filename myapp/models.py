from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator
from django.db import models, transaction
import uuid
from datetime import timedelta
from decimal import Decimal



class Branch(models.Model):
    """Model representing different branches/offices"""
    name = models.CharField(
        max_length=100, 
        unique=True, 
        verbose_name="Branch Name*"
    )
    address = models.TextField(verbose_name="Address*")
    city = models.CharField(max_length=100, verbose_name="City*")
    state = models.CharField(max_length=100, verbose_name="State")
    country = models.CharField(max_length=100, verbose_name="Country", default="India")
    pincode = models.CharField(max_length=10, blank=True, verbose_name="Pincode")
    contact_no = models.CharField(max_length=20, verbose_name="Contact No.*")
    additional_contact_no = models.CharField(
        max_length=20, 
        blank=True, 
        verbose_name="Additional Contact No."
    )
    email = models.EmailField(blank=True, verbose_name="Email ID")

    image = models.ImageField(
        upload_to='branch_images/',
        blank=True,
        null=True,
        verbose_name="Branch Image"
    )

    services_interest = models.BooleanField(
        default=False,
        verbose_name="Services (Services management, its billing & inventory)"
    )
    sales_interest = models.BooleanField(
        default=False,
        verbose_name="Sales (Sales billing & inventory)"
    )
    distribution_interest = models.BooleanField(
        default=False,
        verbose_name="Distribution (Orders & channels management)"
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_branches',
        verbose_name="Created By"
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Branch"
        verbose_name_plural = "Branches"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} - {self.city}"






class UserProfile(models.Model):
    """Extended user profile with branch assignment"""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name="User Account"
    )

    primary_branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='primary_staff',
        verbose_name="Primary Branch",
        help_text="User's primary/default branch"
    )

    assigned_branches = models.ManyToManyField(
        Branch,
        related_name='assigned_staff',
        blank=True,
        verbose_name="Assigned Branches",
        help_text="Branches this user has access to"
    )

    role = models.CharField(
        max_length=50,
        default='',
        verbose_name="User Role",
        help_text="Enter user's role in the system (e.g., Branch Manager, Engineer)"
    )

    phone = models.CharField(
        max_length=15,
        blank=True,
        verbose_name="Phone Number"
    )

    company_name = models.CharField(
        max_length=255, 
        blank=True, 
        verbose_name="Company Name"
    )

    date_of_joining = models.DateField(
        default=timezone.now,
        verbose_name="Date of Joining"
    )

    profile_image = models.ImageField(
        upload_to='profile_images/%Y/%m/',
        blank=True,
        null=True,
        verbose_name="Profile Picture"
    )

    show_only_assigned_jobsheets = models.BooleanField(
        default=False,
        verbose_name="Show only assigned Jobsheets",
        help_text="Restrict user to see only jobsheets assigned to them"
    )

    restrict_view_other_users = models.BooleanField(
        default=False,
        verbose_name="Restrict from seeing other users",
        help_text="Restrict this user from seeing other users of the branch"
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="Is Active",
        help_text="Deactivate user access instead of deleting"
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_profiles',
        verbose_name="Created By"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"
        ordering = ['user__username']
        indexes = [
            models.Index(fields=['primary_branch', 'role']),
            models.Index(fields=['is_active']),
            models.Index(fields=['role']),
            models.Index(fields=['show_only_assigned_jobsheets']),
            models.Index(fields=['restrict_view_other_users']),
        ]


    def __str__(self):
        branch_count = self.assigned_branches.count()
        return f"{self.user.get_full_name() or self.user.username} - {self.role} ({branch_count} branches)"
    
    def get_all_assigned_branches(self):
        """Get all branches assigned to this user"""
        return self.assigned_branches.all()
    
    def is_assigned_to_branch(self, branch_id):
        """Check if user is assigned to specific branch"""
        return self.assigned_branches.filter(id=branch_id).exists()




class CustomerInformations(models.Model):
    """Model representing customer information"""

    surname = models.CharField(
        max_length=100,
        verbose_name="surname",
        help_text="Enter a descriptive surname"
    )
    
    first_name = models.CharField(
        max_length=100, 
        verbose_name="First Name*"
    )
    last_name = models.CharField(
        max_length=100, 
        verbose_name="Last Name*"
    )
    
    mobile_number = models.CharField(
        max_length=15, 
        verbose_name="Mobile Number*",
        unique=True  
    )

    alternate_mobile_number = models.CharField(
        max_length=15, 
        blank=True,
        verbose_name="Alternate Mobile Number"
    )

    email_id = models.EmailField(
        null=True,
        blank=True,
        verbose_name="Email ID"
    )
    
    address1 = models.TextField(
        null=True,
        blank=True,
        verbose_name="Address Line 1*"
    )

    address2 = models.TextField(
        null=True,
        blank=True,
        verbose_name="Address Line 2"
    )
    
    gstin = models.CharField(
        max_length=15,
        blank=True,
        verbose_name="GSTIN"
    )
    
    branches = models.ManyToManyField(
        'Branch',
        through='CustomerBranch',
        related_name='customers'
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_customers',
        verbose_name="Created By"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    is_active = models.BooleanField(
        default=True,
        verbose_name="Is Active"
    )
    
    class Meta:
        verbose_name = "Customer Information"
        verbose_name_plural = "Customer Information"
        ordering = ['first_name', 'last_name']
        indexes = [
            models.Index(fields=['mobile_number']),
            models.Index(fields=['last_name', 'first_name']),
        ]
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.mobile_number}"
    

    @property
    def full_name(self):
        """Return customer's full name"""
        return f"{self.first_name} {self.last_name}"




class CustomerBranch(models.Model):
    """Through model for Customer-Branch relationship"""
    customer = models.ForeignKey(
        CustomerInformations,
        on_delete=models.CASCADE,
        related_name='customer_branches'
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.CASCADE,
        related_name='branch_customers'
    )
    created_at = models.DateTimeField(auto_now_add=True) 
    
    class Meta:
        verbose_name = "Customer Branch Association"
        verbose_name_plural = "Customer Branch Associations"
    
    def __str__(self):
        return f"{self.customer.full_name} - {self.branch.name}"


# products details



class ProductInformations(models.Model):
    """Model representing product information for job sheets"""

    PRODUCT_TYPE_CHOICES = [
        ('desktop', 'Desktop'),
        ('laptop', 'Laptop'),
        ('mobile', 'Mobile Phone'),
        ('tablet', 'Tablet'),
        ('printer', 'Printer'),
        ('other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('warranty', 'Warranty'),
        ('non_warranty', 'Non Warranty'),
        ('amc', 'AMC'),
        ('return', 'Return'),
    ]

    product_type = models.CharField(
        max_length=50,
        choices=PRODUCT_TYPE_CHOICES,
        verbose_name="Product Type*"
    )

    brand = models.CharField(
        max_length=100,
        verbose_name="Brand*"
    )

    model_name = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Model Name"
    )

    model_number = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Model Number"
    )

    color = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Colour"
    )

    configuration = models.TextField(
        blank=True,
        verbose_name="Product Configuration",
        help_text="i5 Processor, 8GB RAM etc."
    )

    password_info = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Password / Passcode / Pattern"
    )

    serial_number_1 = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="SI No. / IMEI No. 1"
    )

    serial_number_2 = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="SI No. / IMEI No. 2"
    )

    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        blank=True,
        null=True
    )

    warranty_reference = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Warranty Reference"
    )

    reported_problems = models.JSONField(
        default=list,
        blank=True,
        verbose_name="Reported Problems"
    )

    problem_description = models.TextField(
        blank=True,
        verbose_name="Problem Description"
    )

    product_condition = models.TextField(
        blank=True,
        verbose_name="Physical Condition"
    )

    estimated_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)]
    )

    advance_paid = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)]
    )

    customer = models.ForeignKey(
        'CustomerInformations',
        on_delete=models.CASCADE,
        related_name='products',
        blank=True,
        null=True
    )

    branch = models.ForeignKey(
        'Branch',
        on_delete=models.CASCADE,
        related_name='products'
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='created_products'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['brand', 'model_name']),
            models.Index(fields=['serial_number_1']),
            models.Index(fields=['product_type']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.brand} {self.model_name} ({self.serial_number_1})"




class ProductImage(models.Model):
    """Model for storing product images with condition notes"""
    
    product = models.ForeignKey(
        'ProductInformations',
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name="Product"
    )
    
    image1 = models.ImageField(
        upload_to='product_images/%Y/%m/%d/',
        blank=True,
        null=True,
        verbose_name="Image 1"
    )
    
    image2 = models.ImageField(
        upload_to='product_images/%Y/%m/%d/',
        blank=True,
        null=True,
        verbose_name="Image 2"
    )
    
    image3 = models.ImageField(
        upload_to='product_images/%Y/%m/%d/',
        blank=True,
        null=True,
        verbose_name="Image 3"
    )
    
    image4 = models.ImageField(
        upload_to='product_images/%Y/%m/%d/',
        blank=True,
        null=True,
        verbose_name="Image 4"
    )
    
    image5 = models.ImageField(
        upload_to='product_images/%Y/%m/%d/',
        blank=True,
        null=True,
        verbose_name="Image 5"
    )
    
    image6 = models.ImageField(
        upload_to='product_images/%Y/%m/%d/',
        blank=True,
        null=True,
        verbose_name="Image 6"
    )
    
    image7 = models.ImageField(
        upload_to='product_images/%Y/%m/%d/',
        blank=True,
        null=True,
        verbose_name="Image 7"
    )
    
    image8 = models.ImageField(
        upload_to='product_images/%Y/%m/%d/',
        blank=True,
        null=True,
        verbose_name="Image 8"
    )
    
    image9 = models.ImageField(
        upload_to='product_images/%Y/%m/%d/',
        blank=True,
        null=True,
        verbose_name="Image 9"
    )
    
    image10 = models.ImageField(
        upload_to='product_images/%Y/%m/%d/',
        blank=True,
        null=True,
        verbose_name="Image 10"
    )
    
    condition_of_product = models.TextField(
        blank=True,
        verbose_name="Physical Condition"
    )
    
    image_date = models.DateField(
        auto_now_add=True,
        verbose_name="Image Date"
    )
    
    class Meta:
        ordering = ['-image_date']
        verbose_name = "Product Image"
        verbose_name_plural = "Product Images"
        indexes = [
            models.Index(fields=['product', 'image_date']),
        ]
    
    def __str__(self):
        return f"{self.product} - {self.image_date}"
    
    def get_images_list(self):
        """Return list of non-empty images"""
        images = []
        for i in range(1, 11):
            image = getattr(self, f'image{i}')
            if image:
                images.append(image)
        return images
    
    def get_images_count(self):
        """Return count of uploaded images"""
        return len(self.get_images_list())





class ReceivedItems(models.Model):
    """Items received with a job sheet"""

    job_sheet = models.ForeignKey(
        'JobSheet',
        on_delete=models.CASCADE,
        related_name='received_items'
    )

    item_name = models.CharField(
        max_length=100,
        verbose_name="Received Item*"
    )

    reference_number = models.CharField(
        max_length=100,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.item_name} - {self.job_sheet.job_sheet_number}"




class JobSheet(models.Model):
    SERVICE_TYPES = [
        ('carry_in', 'Carry In'),
        ('pick_up', 'Pick Up'),
        ('on_site', 'On Site'),
    ]

    service_type = models.CharField(
        max_length=20,
        choices=SERVICE_TYPES,
        default='carry_in'
    )

    job_sheet_number = models.CharField(
        max_length=20,
        unique=True,
        editable=False
    )

    quotation_status = models.CharField(
        max_length=20,
        default='',
        blank=True,
        null=True
    )

    customer = models.ForeignKey(
        'CustomerInformations',
        on_delete=models.CASCADE,
        related_name='job_sheets'
    )

    product = models.ForeignKey(
        ProductInformations,
        on_delete=models.PROTECT,
        related_name='job_sheets'
    )

    branch = models.ForeignKey(
        'Branch',
        on_delete=models.CASCADE,
        related_name='job_sheets'
    )


    current_assignee = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='currently_assigned_job_sheets'
    )
    
    current_status = models.CharField(
        max_length=50,
        default='OPEN'
    )

    job_sheet_date = models.DateField(auto_now_add=True)

    expected_completion_date = models.DateField(
        blank=True,
        null=True
    )

    is_active = models.BooleanField(default=True)

    send_notifications = models.BooleanField(default=False)

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='created_job_sheets'
    )

    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='updated_job_sheets'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['job_sheet_number']),
            models.Index(fields=['customer', 'branch']),
            models.Index(fields=['is_active']),
            models.Index(fields=['current_assignee']),
            models.Index(fields=['current_status']),
            models.Index(fields=['created_at']),
        ]
        verbose_name = 'Job Sheet'
        verbose_name_plural = 'Job Sheets'

    def __str__(self):
        return self.job_sheet_number or f"JobSheet-{self.id}"

    @property
    def job_sheet_created_date(self):
        return self.created_at.strftime('%d-%b-%Y')

    @property
    def job_sheet_created_time(self):
        return self.created_at.strftime('%I:%M %p')

    def clean(self):
        """Validate the model before saving"""
        super().clean()
        
        if not self.branch_id:
            raise ValidationError("Branch is required to generate job sheet number")

    def save(self, *args, **kwargs):
        """
        Save the JobSheet instance with auto-generated job sheet number
        """
        if not self.pk and not self.job_sheet_number:
            self._generate_job_sheet_number()
        
        super().save(*args, **kwargs)
    
    def _generate_job_sheet_number(self):
        """
        Generate sequential job sheet number per branch
        Format: {branch_number}JS{sequential_number:03d}
        Examples: 
        - Branch 1: 1JS001, 1JS002, 1JS003, ...
        - Branch 2: 2JS001, 2JS002, 2JS003, ...
        - Branch with code 'B1': B1JS001, B1JS002, ...
        """

        with transaction.atomic():
            if hasattr(self.branch, 'code') and self.branch.code:
                branch_id = str(self.branch.code)
            else:
                branch_id = str(self.branch.id)
            prefix = f"{branch_id}JS"
            
            last_job_sheet = JobSheet.objects.filter(
                job_sheet_number__startswith=prefix
            ).order_by('-job_sheet_number').first()
            
            if last_job_sheet:
                try:
                    last_number = int(last_job_sheet.job_sheet_number.replace(prefix, ""))
                    next_number = last_number + 1
                except (ValueError, AttributeError):
                    next_number = 1
            else:
                next_number = 1
            
            self.job_sheet_number = f"{prefix}{next_number:03d}"
            
            counter = 1
            while JobSheet.objects.filter(job_sheet_number=self.job_sheet_number).exists():
                next_number += 1
                self.job_sheet_number = f"{prefix}{next_number:03d}"
                counter += 1
                if counter > 100:  
                    timestamp = datetime.datetime.now().strftime('%H%M%S')
                    self.job_sheet_number = f"{prefix}{next_number:03d}_{timestamp}"
                    break

    



class JobSheetHistory(models.Model):
    job_sheet = models.ForeignKey(
        JobSheet,
        on_delete=models.CASCADE,
        related_name='histories'
    )
    
    action_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='job_actions'
    )
    
    status = models.CharField(max_length=50)
    
    assignee = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assignment_history'
    )
    
    remarks = models.TextField(blank=True)
    
    sms_sent_to_assignee = models.BooleanField(default=False)
    sms_sent_to_customer = models.BooleanField(default=False)
    sms_sent_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['job_sheet', 'status']),
            models.Index(fields=['assignee']),
            models.Index(fields=['created_at']),
        ]
        verbose_name = 'Job Sheet History'
        verbose_name_plural = 'Job Sheet Histories'
    
    def __str__(self):
        return f"{self.job_sheet.job_sheet_number} - {self.status} - {self.created_at.strftime('%d-%b-%Y %I:%M %p')}"




class RemarkHistory(models.Model):
    """Model to store individual remarks for job sheets"""
    job_sheet = models.ForeignKey(
        JobSheet,
        on_delete=models.CASCADE,
        related_name='remark_histories'
    )
    
    remark_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='job_remarks'
    )
    
    remark_text = models.TextField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['job_sheet', 'created_at']),
            models.Index(fields=['created_at']),
        ]
        verbose_name = 'Job Sheet Remark'
        verbose_name_plural = 'Job Sheet Remarks'
    
    def __str__(self):
        return f"Remark on {self.job_sheet.job_sheet_number} - {self.created_at.strftime('%d-%b-%Y %I:%M %p')}"


 

class InitialCheckInformation(models.Model):
    """Model representing initial check information for a job sheet"""
    
    MOVE_TO_CHOICES = [
        ('return_without_repair', 'Return Without Repair'),
        ('pending', 'Pending'),
        ('parts_pending', 'Parts Pending'),
        ('service', 'Service'),
    ]
    
    job_sheet = models.OneToOneField(
        'JobSheet',
        on_delete=models.CASCADE,
        related_name='initial_check',
        primary_key=True  
    )
    
    
    initial_check_date = models.DateField(
        verbose_name="Date*",
        help_text="Date of initial check"
    )
    
    revised_estimate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name="Revised Estimate",
        validators=[MinValueValidator(0)]
    )
    
    problem_diagnosed = models.TextField(
        verbose_name="Problem Diagnosed*",
        help_text="Detailed diagnosis of the problem"
    )
    
    move_to = models.CharField(
        max_length=30,
        choices=MOVE_TO_CHOICES,
        blank=True,
        null=True,
        verbose_name="Move to"
    )
    
    send_notification = models.BooleanField(
        default=False,
        verbose_name="Send Notification",
        help_text="Send SMS and Email notifications to customer about initial check completion"
    )
    
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_initial_checks'
    )
    
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_initial_checks'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Initial Check Information"
        verbose_name_plural = "Initial Check Information"
        indexes = [
            models.Index(fields=['job_sheet']),
            models.Index(fields=['initial_check_date']),
            models.Index(fields=['move_to']),
        ]
    
    def __str__(self):
        return f"Initial Check - {self.job_sheet.job_sheet_number}"
    
    def send_notifications(self):
        """Method to send both SMS and email notifications if enabled"""
        if self.send_notification:
            # Add your SMS and email sending logic here
            # send_sms(self.job_sheet.customer.phone, "Initial check completed for your job")
            # send_email(self.job_sheet.customer.email, "Initial Check Complete", message)
            return True
        return False



# service informations

class ServiceInformation(models.Model):
    """Captures technical work details after Initial Check"""
    job_sheet = models.OneToOneField(
        'JobSheet', 
        on_delete=models.CASCADE, 
        related_name='service_info'
    )
    service_date = models.DateField(verbose_name="Service Date*")
    internal_remarks = models.TextField(verbose_name="Service Remarks (Internal)*")
    customer_remarks = models.TextField(blank=True, null=True, verbose_name="Service Remarks for Customer")
    send_notifications = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Service Info for {self.job_sheet.job_sheet_number}"



class ServiceSparePart(models.Model):
    """Tracks physical parts used during the service process"""
    service_info = models.ForeignKey(
        ServiceInformation, 
        on_delete=models.CASCADE, 
        related_name='spare_parts'
    )
    part_name = models.CharField(max_length=255)
    part_type = models.CharField(max_length=50, default='Self')
    status = models.CharField(max_length=50, blank=True, null=True)
    warranty = models.CharField(max_length=20, choices=[('yes', 'Yes'), ('no', 'No')], default='yes')
    batch = models.CharField(max_length=100, blank=True, null=True)
    hsn_code = models.CharField(max_length=50, blank=True, null=True)
    serial_no = models.CharField(max_length=100, blank=True, null=True)
    new_warranty_details = models.CharField(max_length=255, blank=True, null=True)
    rate = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    
    @property
    def job_sheet(self):
        """Get the associated job sheet"""
        return self.service_info.job_sheet if self.service_info else None
    
    @property
    def job_sheet_number(self):
        """Get the job sheet number"""
        return self.service_info.job_sheet.job_sheet_number if self.service_info and self.service_info.job_sheet else None
    
    def __str__(self):
        return f"{self.part_name} (x{self.quantity}) - {self.job_sheet_number}"






class Quotation(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('sent', 'Sent to Customer'),
        ('approve', 'Approve'),
        ('cancel', 'Cancel'),
        ('reject', 'Reject'),
        ('FOR_APPROVAL', 'For Approval'),
    ]
    
    quotation_number = models.CharField(max_length=50, unique=True)
    jobsheet = models.OneToOneField(JobSheet, on_delete=models.CASCADE, related_name='quotation')
    valid_until = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    grand_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    
    email_sent_at = models.DateTimeField(null=True, blank=True)
    email_opened_at = models.DateTimeField(null=True, blank=True)
    customer_action_at = models.DateTimeField(null=True, blank=True)
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_quotations'
    )
    
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_quotations'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.quotation_number} ({self.status})"
    
    def get_customer_approve_url(self):
        """Generate customer approval URL with UUID"""
        from django.urls import reverse
        return reverse('quotation-customer-action', kwargs={
            'uuid': self.uuid,
            'action': 'approve'
        })
    
    def get_customer_reject_url(self):
        """Generate customer rejection URL with UUID"""
        from django.urls import reverse
        return reverse('quotation-customer-action', kwargs={
            'uuid': self.uuid,
            'action': 'reject'
        })
    
    def get_customer_view_url(self):
        """Generate customer view URL with UUID"""
        from django.urls import reverse
        return reverse('quotation-customer-view', kwargs={'uuid': self.uuid})
    
    def is_valid_for_customer_action(self):
        """Check if quotation is still valid for customer action"""
        if self.status != 'sent':
            return False
        if self.valid_until and self.valid_until < timezone.now().date():
            return False
        return True
    
    def save(self, *args, **kwargs):
        is_new = not self.pk
        old_status = None
        
        if not is_new:
            old_instance = Quotation.objects.filter(pk=self.pk).first()
            if old_instance:
                old_status = old_instance.status
        
        if not self.quotation_number:
            last_quotation = Quotation.objects.order_by('-id').first()
            
            if last_quotation and last_quotation.quotation_number:
                try:
                    last_number = int(last_quotation.quotation_number.split('-')[1])
                    new_number = last_number + 1
                except (IndexError, ValueError):
                    new_number = 1
            else:
                new_number = 1
            self.quotation_number = f"Q-{new_number:04d}"
        
        super().save(*args, **kwargs)
        
        if is_new:
            QuotationHistory.objects.create(
                quotation=self,
                action_by=self.created_by,
                status=self.status,
                remarks="Quotation created"
            )
        elif old_status and old_status != self.status:
            QuotationHistory.objects.create(
                quotation=self,
                action_by=self.updated_by,
                status=self.status,
                remarks=f"Status changed from {old_status} to {self.status}"
            )
    
    def update_grand_total(self):
        """Calculate and update grand total from all charges"""
        from django.db.models import Sum
        
        service_total = self.service_charges.aggregate(total=Sum('total'))['total'] or 0
        component_total = self.component_charges.aggregate(total=Sum('total'))['total'] or 0
        self.grand_total = service_total + component_total
        self.save(update_fields=['grand_total', 'updated_at'])
        return self.grand_total
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Quotation'
        verbose_name_plural = 'Quotations'





class QuotationComponentCharge(models.Model):
    """Component charges for quotation only"""
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name='component_charges')
    
    rate_including_tax = models.BooleanField(default=False)
    name = models.CharField(max_length=200)
    batch = models.CharField(max_length=100, blank=True, null=True)
    warranty = models.CharField(max_length=100, blank=True, null=True)
    hsn_code = models.CharField(max_length=50)
    unit_quantity = models.PositiveIntegerField(default=1)
    rate = models.DecimalField(max_digits=10, decimal_places=2)
    
    discount_per_unit = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    sub_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    tax_name = models.CharField(max_length=100, blank=True, null=True)
    tax_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - ₹{self.total}"
    
    class Meta:
        verbose_name = 'Quotation Component Charge'
        verbose_name_plural = 'Quotation Component Charges'
        ordering = ['-created_at']




class QuotationHistory(models.Model):
    """Track quotation status changes history"""
    quotation = models.ForeignKey(
        Quotation, 
        on_delete=models.CASCADE, 
        related_name='histories'
    )
    
    action_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quotation_actions'
    )
    
    status = models.CharField(max_length=50)  
    
    remarks = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']  
        indexes = [
            models.Index(fields=['quotation', 'status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['action_by']),
        ]
        verbose_name = 'Quotation History'
        verbose_name_plural = 'Quotation Histories'
    
    def __str__(self):
        return f"{self.quotation.quotation_number} - {self.status} - {self.created_at.strftime('%d-%b-%Y %I:%M %p')}"
    
    @property
    def formatted_date(self):
        return self.created_at.strftime('%d-%b-%Y')
    
    @property
    def formatted_time(self):
        return self.created_at.strftime('%I:%M%p').lower()
    
    @property
    def formatted_datetime(self):
        return f"{self.formatted_date} {self.formatted_time}"




class InternalRemark(models.Model):
    """
    Model for storing internal remarks/comments on job sheets
    One JobSheet can have multiple internal remarks
    These are meant for internal staff communication only
    """

    job_sheet = models.ForeignKey(
        JobSheet, 
        on_delete=models.CASCADE, 
        related_name='internal_remarks',
        help_text="The job sheet this internal remark belongs to"
    )

    remark = models.TextField(
        help_text="Internal remark content"
    )

    created_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='created_internal_remarks',
        help_text="User who created this internal remark"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when internal remark was created"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Timestamp when internal remark was last updated"
    )
    
    class Meta:
        ordering = ['-created_at']  
        indexes = [
            models.Index(fields=['job_sheet', '-created_at']),
            models.Index(fields=['created_by']),
        ]
        verbose_name = 'Internal Remark'
        verbose_name_plural = 'Internal Remarks'
    
    def __str__(self):
        return f"Internal Remark on {self.job_sheet} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"









class BillingInformation(models.Model):
    class ServiceType(models.TextChoices):
        FREE = 'free', 'Free Service'
        PAID = 'paid', 'Paid Service'

    class DeliveryStatus(models.TextChoices):
        DELIVERED = 'delivered', 'Delivered'
        DELIVERED_WITHOUT_PAYMENT = 'delivered_without_payment', 'Delivered without payment'

    
    jobsheet = models.OneToOneField(
        'JobSheet',
        on_delete=models.CASCADE,
        related_name='billing_information',
        null=True,
        blank=True
    )

    service_type = models.CharField(
        max_length=100, 
        choices=ServiceType.choices,
        default=ServiceType.PAID
    )
    
    total_sub_total = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Total Sub Total")
    total_tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Total Tax Amount")
    grand_total = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Grand Total")
    
    advance_paid = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        verbose_name="Advance Paid"
    )
    
    total_payable = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        verbose_name="Total Payable"
    )
    
    balance_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Balance Amount")
    
    move_to = models.CharField(max_length=255, blank=True)
    delivery_status = models.CharField(
        max_length=30, 
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.DELIVERED
    )
    
    gstin = models.CharField(max_length=100, blank=True, null=True)
    internal_remarks = models.TextField(blank=True)
    customer_remark = models.TextField(blank=True, verbose_name="Customer Remark")
    
    dont_send_alerts = models.BooleanField(
        default=False,
        verbose_name="Don't send SMS and E-mail alerts to the customer"
    )

    payment_method = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Payment Method"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        if self.grand_total and self.advance_paid:
            self.total_payable = Decimal(str(self.grand_total)) - Decimal(str(self.advance_paid))
            self.balance_amount = self.total_payable
        super().save(*args, **kwargs)
    
    def update_totals_from_components(self):
        """Update total amounts from related component charges"""
        if self.jobsheet:
            components = self.jobsheet.component_charges.all()
            
            self.total_sub_total = sum(Decimal(str(c.sub_total or 0)) for c in components)
            self.total_tax_amount = sum(Decimal(str(c.tax_amount or 0)) for c in components)
            self.grand_total = sum(Decimal(str(c.total or 0)) for c in components)
            
            self.save()
    
    def __str__(self):
        return f"Billing #{self.id}"
    
    class Meta:
        verbose_name = "Billing Information"
        verbose_name_plural = "Billing Information"


class ComponentCharge(models.Model):   
    jobsheet = models.ForeignKey(
        'JobSheet',
        on_delete=models.CASCADE,
        related_name='component_charges',
        verbose_name="Job Sheet"
    )
    
    rate_including_tax = models.CharField(max_length=255, blank=True, verbose_name="Rate Including Tax")
    name = models.CharField(max_length=255, verbose_name="Name")
    warranty = models.CharField(max_length=255, blank=True, verbose_name="Warranty")
    hsn_code = models.CharField(max_length=50, blank=True, verbose_name="HSN Code")
    unit_quantity = models.CharField(max_length=255, blank=True, verbose_name="Unit Quantity")
    rate = models.CharField(max_length=255, blank=True, verbose_name="Rate")
    discount_per_unit = models.CharField(max_length=255, blank=True, verbose_name="Discount per Unit Quantity (Rs.)")
    sub_total = models.CharField(max_length=255, blank=True, verbose_name="Sub Total")
    select_tax_class = models.CharField(max_length=100, blank=True, verbose_name="Select Tax Class")
    tax_percent = models.CharField(max_length=255, blank=True, verbose_name="Tax(%)")
    tax_amount = models.CharField(max_length=255, blank=True, verbose_name="Tax Amount")
    total = models.CharField(max_length=255, blank=True, verbose_name="Total (Rs.)")
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.jobsheet and hasattr(self.jobsheet, 'billing_information'):
            self.jobsheet.billing_information.update_totals_from_components()
    
    def delete(self, *args, **kwargs):
        jobsheet = self.jobsheet
        super().delete(*args, **kwargs)
        if jobsheet and hasattr(jobsheet, 'billing_information'):
            jobsheet.billing_information.update_totals_from_components()
    
    class Meta:
        verbose_name = "Component Charge"
        verbose_name_plural = "Component Charges"