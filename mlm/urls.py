from django.urls import path
from .views import register_view, downline_tree_view, home_view

urlpatterns = [
    path('', home_view, name='home'),
    path('register/', register_view, name='register'),
    path('downline/', downline_tree_view, name='downline_tree_self'),
    path('downline/<int:user_id>/', downline_tree_view, name='downline_tree'),
]