from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings
from .models import Application
from .emails import send_application_mail, send_status_update_mail
from .models import Job, SavedJob, Notification

@receiver(post_save, sender=Job)
def notify_users_new_job(sender, instance, created, **kwargs):
    """
    When a new job is created:
    - Send email to all active users
    - Create site notification for all users
    """
    if not created:
        return

    users = User.objects.filter(is_active=True)

    subject = f"New Job Posted: {instance.title}"

    message = f"""
Hello,

A new job opportunity has been posted on AI ResumeSmart.

Job Title : {instance.title}
Company   : {instance.company.name}
Location  : {instance.location or 'Remote'}

Login to AI ResumeSmart and apply now.

Regards,
AI ResumeSmart Team
"""

    email_list = []

    for user in users:
        # Collect emails
        if user.email:
            email_list.append(user.email)

        # Create site notification
        Notification.objects.create(
            user=user,
            title="New Job Posted",
            message=f"{instance.title} at {instance.company.name} is now available."
        )

    # Send email to all users
    if email_list:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=email_list,
            fail_silently=True
        )

@receiver(post_save, sender=SavedJob)
def notify_job_saved(sender, instance, created, **kwargs):
    """
    When a user saves a job:
    - Send confirmation email to that user
    - Create site notification
    """
    if not created:
        return

    user = instance.user
    job = instance.job

    # Site notification
    Notification.objects.create(
        user=user,
        title="Job Saved",
        message=f"You have successfully saved the job: {job.title}"
    )

    # Email notification
    if user.email:
        send_mail(
            subject="Job Saved Successfully",
            message=f"""
Hello {user.username},

You have successfully saved the job.

Job Title : {job.title}
Company   : {job.company.name}

You can view this job anytime from your saved jobs section.

Regards,
AI ResumeSmart Team
""",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True
        )

@receiver(post_save, sender=Application)
def application_created(sender, instance, created, **kwargs):
    if created:
        send_application_mail(instance.applicant, instance.job)
    else:
        send_status_update_mail(instance)