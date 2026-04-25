from django.urls import path

from . import views

urlpatterns = [
    path("auth/register/", views.register_view, name="register"),
    path("auth/login/", views.login_view, name="login"),
    path("auth/logout/", views.logout_view, name="logout"),
    path("auth/profile/", views.profile_view, name="profile"),
    path("access/rules/", views.access_rules_view, name="access-rules"),
    path("access/rules/<int:rule_id>/", views.access_rule_detail_view, name="access-rule-detail"),
    path("resources/<str:element_code>/", views.mock_resource_collection_view, name="resource-collection"),
    path("resources/<str:element_code>/<int:item_id>/", views.mock_resource_detail_view, name="resource-detail"),
]
