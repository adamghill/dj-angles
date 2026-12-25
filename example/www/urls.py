from django.urls import path, re_path
from www import views

app_name = "www"

urlpatterns = [
    path("view_include", views.view_include, name="view_include"),
    path("ajax-form/greeting", views.ajax_form_greeting, name="ajax_form_greeting"),
    path("ajax-form/search", views.ajax_form_search, name="ajax_form_search"),
    path("ajax-form/upload", views.ajax_form_upload, name="ajax_form_upload"),
    path("attributes", views.attributes, name="attributes"),
    path("expressions", views.expressions, name="expressions"),
    path("forms", views.forms, name="forms"),
    path("call-and-model", views.call_and_model, name="call_and_model"),
    re_path(r".*", views.view),
]
