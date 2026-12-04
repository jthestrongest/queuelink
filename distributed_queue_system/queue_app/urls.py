from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path(
        "dashboard/customer/",
        views.customer_dashboard,
        name="customer_dashboard",
    ),
    path(
        "dashboard/staff/",
        views.staff_dashboard,
        name="staff_dashboard",
    ),
    path(
        "dashboard/admin/",
        views.admin_dashboard,
        name="admin_dashboard",
    ),
    path("ticket/take/", views.take_ticket, name="take_ticket"),
    path("ticket/cancel/", views.cancel_ticket, name="cancel_ticket"),
    path(
        "staff/call-next/",
        views.call_next_customer,
        name="call_next_customer",
    ),
    path(
        "staff/finish-ticket/",
        views.finish_ticket,
        name="finish_ticket",
    ),
    path(
        "staff/recall/",
        views.recall_ticket,
        name="recall_ticket",
    ),
    path(
        "manage/users/<int:user_id>/toggle/",
        views.toggle_user_active,
        name="toggle_user_active",
    ),
    path(
        "manage/settings/",
        views.update_queue_settings,
        name="update_queue_settings",
    ),
    path(
        "api/customer-status/",
        views.customer_status_api,
        name="customer_status_api",
    ),
    path(
        "api/staff-queue/",
        views.staff_queue_api,
        name="staff_queue_api",
    ),
]
