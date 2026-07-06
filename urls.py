from myapp import views
from django.urls import path

urlpatterns = [
    path('',views.home,name='home'),
    path('login',views.login,name='login'),
    path('logout',views.logout_web,name='logout'),

# ================Admin ================================================================
    path('admin_home', views.admin_home, name='admin_home'),
    path('admin_manage_user_details',views.admin_manage_user_details,name='admin_manage_user_details'),
    path('admin_view_users', views.admin_view_users, name='admin_view_users'),
    path('otp', views.otp, name='otp'),

# ================DNA Analysis =========================================================
    path('upload_dna', views.upload_dna, name='upload_dna'),
    path('view_dna_results/<int:analysis_id>', views.view_dna_results, name='view_dna_results'),
]