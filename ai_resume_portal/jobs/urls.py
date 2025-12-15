from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = "jobs"

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('profile/', views.profile_view, name='profile'),
    path('', views.dashboard, name='dashboard'),
    path('jobs/', views.job_list, name='job_list'),
    path('job/<int:pk>/', views.job_detail, name='job_detail'),

   
    path('upload-resume/', views.upload_resume, name='upload_resume'),
    path('resumes/<int:pk>/', views.resume_detail, name='resume_detail'),
    path('resume/<int:pk>/delete/', views.delete_resume, name='delete_resume'),

    path('jobs/<int:job_pk>/apply/<int:resume_pk>/', views.apply_job, name='apply_job'),
    path('jobs/<int:job_pk>/save-toggle/', views.toggle_save_job, name='toggle_save_job'),
    path('my-applications/', views.my_applications, name='my_applications'),
    path('hr/application/<int:application_pk>/change-status/', views.hr_change_status, name='hr_change_status'),


    # HR side (company owners)
    path('company/<int:company_pk>/applicants/', views.hr_company_applicants, name='hr_company_applicants'),

    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),

    path("password-reset/",
         auth_views.PasswordResetView.as_view(
             template_name="registration/password_reset_form.html",
             email_template_name="registration/password_reset_email.html",
             subject_template_name="registration/password_reset_subject.txt",
             success_url="/password-reset/done/"
         ),
         name="password_reset"),

    path("password-reset/done/",
         auth_views.PasswordResetDoneView.as_view(
             template_name="registration/password_reset_done.html"
         ),
         name="password_reset_done"),

    path("reset/<uidb64>/<token>/",
         auth_views.PasswordResetConfirmView.as_view(
             template_name="registration/password_reset_confirm.html",
             success_url="/reset/done/"
         ),
         name="password_reset_confirm"),

    path("reset/done/",
         auth_views.PasswordResetCompleteView.as_view(
             template_name="registration/password_reset_complete.html"
         ),
         name="password_reset_complete"),
]
