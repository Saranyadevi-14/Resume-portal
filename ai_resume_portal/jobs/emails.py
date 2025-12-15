from django.core.mail import send_mail
from django.conf import settings

def send_application_mail(user, job):
    send_mail(
        subject="Application Received",
        message=f"""
Hi {user.username},

You have successfully applied for {job.title}.
Our team will review your profile and get back to you.

Thank you,
AI ResumeSmart Team
""",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )


def send_status_update_mail(app):
    send_mail(
        subject=f"Application Update – {app.job.title}",
        message=f"""
Hi {app.applicant.username},

Your application status has been updated to:
{app.get_status_display()}

Regards,
AI ResumeSmart Team
""",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[app.applicant.email],
    )
