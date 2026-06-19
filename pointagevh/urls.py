from django.urls import path

from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),
    path('responsable/pointage/<int:session_id>/', views.responsable_pointage, name='responsable_pointage'),
    path('responsable/ajouter-membre/', views.member_add, name='member_add'),
    path('admin/supprimer-membre/<int:member_id>/', views.member_delete, name='member_delete'),
    path('admin/modifier-membre/<int:member_id>/', views.member_edit, name='member_edit'),
    path('admin/utilisateurs/', views.user_management, name='user_management'),
    path('admin/utilisateurs/modifier/<int:user_id>/', views.user_edit, name='user_edit'),
    path('admin/utilisateurs/supprimer/<int:user_id>/', views.user_delete, name='user_delete'),
    path('admin/membres/', views.member_list, name='member_list'),
    path('admin/departements/', views.department_management, name='department_management'),
    path('admin/departements/modifier/<int:department_id>/', views.department_edit, name='department_edit'),
    path('admin/departements/supprimer/<int:department_id>/', views.department_delete, name='department_delete'),
    
    path('admin/tribus/', views.tribe_management, name='tribe_management'),
    path('admin/tribus/modifier/<int:tribe_id>/', views.tribe_edit, name='tribe_edit'),
    path('admin/tribus/supprimer/<int:tribe_id>/', views.tribe_delete, name='tribe_delete'),

    path('admin/activites/nouvelle/', views.activity_create, name='activity_create'),
    path('admin/activites/nouvelle/delete/<int:activity_id>/', views.activity_delete_inline, name='activity_delete_inline'),
    path('admin/activites/nouvelle/update/<int:activity_id>/', views.activity_update_inline, name='activity_update_inline'),

    path('membres/ajouter/<int:session_id>/', views.presence_mark, name='presence_mark'),
    path('membres/ajouter/', views.choose_presence_session, name='choose_presence_session'),
]
