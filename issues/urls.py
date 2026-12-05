from django.urls import path

from issues import views

# These paths come after the "api/" prefix set in devtrack/urls.py
urlpatterns = [
    path('reporters/', views.reporters_api, name='reporters'),
    path('issues/', views.issues_api, name='issues'),
]
