"""Serve the compiled SPA alongside the isolated browser-test API."""
from django.conf import settings
from django.urls import re_path
from django.views.static import serve
from .urls import urlpatterns as api_patterns
dist=settings.BASE_DIR.parent/"frontend"/"dist"
def spa(request,path):
    relative=path if path.startswith("assets/") or path=="campus.jpg" else "index.html"
    return serve(request,relative,document_root=dist)
urlpatterns=[*api_patterns,re_path(r"^(?P<path>.*)$",spa)]
