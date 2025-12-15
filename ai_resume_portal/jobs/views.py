# jobs/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect
from django.contrib.auth.models import User
from .forms import JobApplyForm
from .utils import resume_matches_job
from django.contrib.auth.decorators import user_passes_test


from .models import (
    Job,
    Resume,
    Match,
    Application,
    SavedJob,
    Company,
)
from .utils import parse_resume_file, compute_matches_for_resume


def home(request):
    """Landing page with marketing-style hero."""
    jobs = Job.objects.filter(status='open').order_by('-created_at')[:6]
    total_jobs = Job.objects.count()
    total_resumes = Resume.objects.count()
    total_applications = Application.objects.count()
    context = {
        "jobs": jobs,
        "total_jobs": total_jobs,
        "total_resumes": total_resumes,
        "total_applications": total_applications,
    }
    return render(request, "jobs/home.html", context)


def about(request):
    return render(request, "jobs/about.html")


@login_required
def profile_view(request):
    """Simple user profile page."""
    resumes = Resume.objects.filter(user=request.user).order_by('-uploaded_at')
    applications = Application.objects.filter(applicant=request.user).select_related(
        'job', 'job__company'
    ).order_by('-applied_at')
    saved_jobs = SavedJob.objects.filter(user=request.user).select_related(
        'job', 'job__company'
    )
    context = {
        "resumes": resumes,
        "applications": applications,
        "saved_jobs": saved_jobs,
    }
    return render(request, "jobs/profile.html", context)


@login_required
def dashboard(request):
    jobs = Job.objects.all().order_by('-created_at')[:5]
    recent_resumes = Resume.objects.order_by('-uploaded_at')[:5]
    context = {
        "jobs": jobs,
        "total_jobs": Job.objects.count(),
        "total_resumes": Resume.objects.count(),
        "recent_resumes": recent_resumes,
    }
    return render(request, "jobs/dashboard.html", context)


def job_list(request):
    """Public job list (filter later if you like)."""
    jobs = Job.objects.filter(status='open').order_by('-created_at')
    return render(request, "jobs/job_list.html", {"jobs": jobs})


@login_required
def upload_resume(request):
    if request.method == "POST":
        file = request.FILES.get("file")
        title = request.POST.get("title") or "My Resume"

        if not file:
            messages.error(request, "Please choose a file.")
            return render(request, "jobs/upload_resume.html")

        if not file.name.lower().endswith((".pdf", ".docx")):
            messages.error(request, "Only PDF or DOCX allowed.")
            return render(request, "jobs/upload_resume.html")

        # parse file
        text, total_words, skills_str = parse_resume_file(file)

        resume = Resume.objects.create(
            user=request.user,
            title=title,
            file=file,
            parsed_text=text,
            total_words=total_words,
            main_skills=skills_str,
        )
        messages.success(request, "Resume uploaded & analyzed successfully.")

        # compute matches synchronously
        try:
            compute_matches_for_resume(resume, top_k=5)
        except Exception as e:
            print("Match compute error:", e)

        return redirect("jobs:resume_detail", pk=resume.pk)

    return render(request, "jobs/upload_resume.html")

@login_required
def delete_resume(request, pk):
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    resume.file.delete()
    resume.delete()
    messages.success(request, "Resume removed successfully.")
    return redirect('jobs:profile')


@login_required
def resume_detail(request, pk):
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    return render(request, "jobs/resume_detail.html", {"resume": resume})


# views.py
@login_required
def apply_job(request, job_pk, resume_pk):  
    job = get_object_or_404(Job, pk=job_pk)     
    resume = get_object_or_404(Resume, pk=resume_pk, user=request.user)  

    if not resume_matches_job(resume, job):
        messages.error(request, "Your resume does not meet the required skill match.")
        return redirect('jobs:resume_detail', resume.pk)

    if request.method == 'POST':
        form = JobApplyForm(request.POST)
        if form.is_valid():
            Application.objects.create(
                applicant=request.user,
                job=job,
                resume=resume,
                **form.cleaned_data
            )
            messages.success(request, "Applied successfully!")
            return redirect('jobs:my_applications')
    else:
        form = JobApplyForm()

    return render(request, 'jobs/apply_job.html', {
        'job': job,
        'resume': resume,
        'form': form
    })

@login_required
def job_detail(request, pk):
    job = get_object_or_404(Job, pk=pk, status='open')
    resumes = Resume.objects.filter(user=request.user)

    return render(request, 'jobs/job_detail.html', {
        'job': job,
        'resumes': resumes,
    })



@login_required
@require_POST
def toggle_save_job(request, job_pk):
    job = get_object_or_404(Job, pk=job_pk)
    obj, created = SavedJob.objects.get_or_create(user=request.user, job=job)
    if not created:
        obj.delete()
        saved = False
        messages.info(request, "Job removed from saved list.")
    else:
        saved = True
        messages.success(request, "Job saved to your list.")

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({'saved': saved})
    return redirect(request.META.get('HTTP_REFERER', reverse('jobs:job_list')))


@login_required
def my_applications(request):
    apps = Application.objects.filter(applicant=request.user).select_related(
        'job', 'job__company'
    ).order_by('-applied_at')
    saved = SavedJob.objects.filter(user=request.user).select_related(
        'job', 'job__company'
    )
    return render(
        request,
        'jobs/my_applications.html',
        {'applications': apps, 'saved_jobs': saved},
    )


@login_required
def hr_company_applicants(request, company_pk):
    company = get_object_or_404(Company, pk=company_pk)

    if not (request.user == company.owner or request.user.is_staff):
        messages.error(request, "Not authorized to view this page.")
        return redirect('jobs:dashboard')

    apps = Application.objects.filter(job__company=company).select_related(
        'applicant', 'job', 'resume'
    ).order_by('-applied_at')

    status = request.GET.get('status')
    if status:
        apps = apps.filter(status=status)

    return render(
        request,
        'jobs/hr_applicants.html',
        {'company': company, 'applications': apps},
    )


@login_required
@require_POST
def hr_change_status(request, application_pk):
    application = get_object_or_404(Application, pk=application_pk)
    company = application.job.company

    if not (request.user == company.owner or request.user.is_staff):
        messages.error(request, "Not authorized.")
        return redirect('jobs:dashboard')

    new_status = request.POST.get('status')
    if new_status in dict(Application.STATUS_CHOICES):
        application.status = new_status
        application.save()
        messages.success(
            request,
            f"Application updated to {application.get_status_display()}.",
        )

    return redirect(
        request.META.get(
            'HTTP_REFERER',
            reverse('jobs:hr_company_applicants', args=[company.pk]),
        )
    )


def login_view(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('jobs:home')
    return render(request, 'jobs/login.html')

@login_required
def logout_view(request):
    logout(request)
    return redirect('jobs:home')

def register_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        profile_pic = request.FILES.get("profile_pic")  # optional, if you later add profile model

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already taken.")
            return redirect("jobs:register")

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
        )

        # if you want to immediately log them in
        login(request, user)
        messages.success(request, "Account created successfully.")
        return redirect("jobs:dashboard")

    return render(request, "jobs/register.html")



@login_required
@user_passes_test(lambda u: u.is_staff)
def hr_applications(request):
    applications = Application.objects.select_related(
        'applicant', 'job', 'resume', 'job__company'
    ).order_by('-applied_at')

    status = request.GET.get('status')
    if status:
        applications = applications.filter(status=status)

    return render(
        request,
        'jobs/hr_applications.html',
        {'applications': applications}
    )
