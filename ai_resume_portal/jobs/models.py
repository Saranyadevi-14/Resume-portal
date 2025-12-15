from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.conf import settings

class Company(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=150)
    location = models.CharField(max_length=150, blank=True)
    about = models.TextField(blank=True)
    founded_year = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return self.name


class Job(models.Model):

    CATEGORY_CHOICES = [
        ('software', 'Software Developer'),
        ('web', 'Web Developer'),
        ('fullstack', 'Full Stack Developer'),
        ('data', 'Data Analyst / Data Scientist'),
        ('ml', 'Machine Learning Engineer'),
        ('cloud', 'Cloud Engineer'),
        ('uiux', 'UI/UX Designer'),
        ('qa', 'QA / Testing'),
        ('marketing', 'Marketing'),
        ('sales', 'Sales'),
        ('finance', 'Finance'),
        ('hr', 'Human Resource'),
        ('mechanical', 'Mechanical Engineer'),
        ('civil', 'Civil Engineer'),
        ('other', 'Other'),
    ]

    EXPERIENCE_LEVELS = [
        ('fresher', 'Fresher (0–1 year)'),
        ('junior', 'Junior (1–3 years)'),
        ('mid', 'Mid Level (3–6 years)'),
        ('senior', 'Senior (6+ years)'),
    ]

    SALARY_TYPE = [
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly (CTC)'),
    ]

    STATUS_CHOICES = [
        ('open', 'Open'),
        ('hold', 'On Hold'),
        ('closed', 'Closed'),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    title = models.CharField(max_length=150)
    category = models.CharField(max_length=100, choices=CATEGORY_CHOICES)
    description = models.TextField(blank=True)

    required_skills = models.JSONField(default=list, blank=True)

    experience_level = models.CharField(
    max_length=50,
    choices=EXPERIENCE_LEVELS,
    default="fresher"
)


    salary_type = models.CharField(max_length=10, choices=SALARY_TYPE, default='yearly')
    salary_min = models.IntegerField(null=True, blank=True)
    salary_max = models.IntegerField(null=True, blank=True)

    location = models.CharField(max_length=150, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} at {self.company.name}"


class Resume(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=150)
    file = models.FileField(upload_to='resumes/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    parsed_text = models.TextField(blank=True)
    total_words = models.IntegerField(default=0)
    main_skills = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.title} ({self.user.username})"


class Match(models.Model):
    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name='matches')
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    match_score = models.FloatField(default=0.0)
    matched_skills = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-match_score']

    def __str__(self):
        return f"{self.resume.title} -> {self.job.title} ({self.match_score:.1f})"

class Application(models.Model):
    STATUS_CHOICES = [
        ('applied', 'Applied'),
        ('shortlisted', 'Shortlisted'),
        ('rejected', 'Rejected'),
        ('hired', 'Hired'),
    ]

    applicant = models.ForeignKey(User, on_delete=models.CASCADE)
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    resume = models.ForeignKey(Resume, on_delete=models.SET_NULL, null=True, blank=True)

    why_apply = models.TextField(blank=True, default="")
    experience_years = models.IntegerField(default=0)
    notice_period = models.CharField(max_length=50, default="Immediate")

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='applied'
    )
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('applicant', 'job')





class SavedJob(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='saved_jobs')
    job = models.ForeignKey('Job', on_delete=models.CASCADE, related_name='saved_by')
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'job')

    def __str__(self):
        return f"{self.user.username} saved {self.job.title}"

class JobApplication(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    resume = models.ForeignKey(Resume, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, default="Applied")
    applied_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.resume.title} → {self.job.title}"

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.title}"
