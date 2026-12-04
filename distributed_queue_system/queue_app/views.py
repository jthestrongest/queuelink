import math
from datetime import datetime, time, timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .decorators import role_required
from .forms import AdminUserCreateForm, CustomerSignUpForm, QueueSettingsForm
from .models import QueueSettings, QueueTicket

ACTIVE_STATUSES = [QueueTicket.WAITING, QueueTicket.SERVING]
DEFAULT_SERVICE_MINUTES = 5
SERVICE_SAMPLE_SIZE = 20


# ---------------------------------------------------------------------------
# Small helper functions
# ---------------------------------------------------------------------------

def get_active_ticket(user):
    """Return the customer's waiting or serving ticket, if one exists."""
    return (
        QueueTicket.objects.filter(customer=user, status__in=ACTIVE_STATUSES)
        .order_by("id")
        .first()
    )


def get_serving_ticket():
    """Return the one ticket currently being served."""
    return (
        QueueTicket.objects.filter(status=QueueTicket.SERVING)
        .select_related("customer")
        .order_by("called_at", "id")
        .first()
    )


def get_customer_position(ticket):
    """Count waiting tickets that were created before this ticket."""
    if ticket.status != QueueTicket.WAITING:
        return None
    return QueueTicket.objects.filter(
        status=QueueTicket.WAITING,
        id__lt=ticket.id,
    ).count() + 1


def get_queue_settings():
    return QueueSettings.load()


def get_average_service_minutes():
    """Average minutes from calling to finishing recent served tickets."""
    recent = QueueTicket.objects.filter(
        status=QueueTicket.SERVED,
        called_at__isnull=False,
        finished_at__isnull=False,
    ).order_by("-finished_at").values_list("called_at", "finished_at")[
        :SERVICE_SAMPLE_SIZE
    ]

    durations = [
        (finished - called).total_seconds()
        for called, finished in recent
        if finished > called
    ]
    if not durations:
        return DEFAULT_SERVICE_MINUTES

    average_minutes = sum(durations) / len(durations) / 60
    return max(1, round(average_minutes, 1))


def get_estimated_wait_minutes(position, average_minutes=None):
    """Rough wait estimate: people ahead times the average service time."""
    if not position:
        return None
    if average_minutes is None:
        average_minutes = get_average_service_minutes()
    return max(1, math.ceil(position * average_minutes))


def format_local_time(value, pattern="%I:%M %p"):
    if value is None:
        return None
    return timezone.localtime(value).strftime(pattern)


def local_today_range():
    """Return the UTC start and end of today in the project's time zone."""
    today = timezone.localdate()
    current_timezone = timezone.get_current_timezone()
    start = timezone.make_aware(
        datetime.combine(today, time.min),
        current_timezone,
    )
    end = start + timedelta(days=1)
    return start, end


def dashboard_name_for(user):
    if user.is_superuser:
        return "admin_dashboard"
    if user.is_staff:
        return "staff_dashboard"
    return "customer_dashboard"


def customer_name(user):
    full_name = user.get_full_name().strip()
    return full_name or user.username


# ---------------------------------------------------------------------------
# General pages
# ---------------------------------------------------------------------------

def home(request):
    if not request.user.is_authenticated:
        return redirect("login")
    return redirect(dashboard_name_for(request.user))


def register(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = CustomerSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Your customer account is ready.")
            return redirect("customer_dashboard")
    else:
        form = CustomerSignUpForm()

    return render(request, "queue_app/register.html", {"form": form})


# ---------------------------------------------------------------------------
# Customer pages
# ---------------------------------------------------------------------------

@role_required("customer")
def customer_dashboard(request):
    active_ticket = get_active_ticket(request.user)
    latest_ticket = (
        QueueTicket.objects.filter(customer=request.user)
        .order_by("-id")
        .first()
    )
    display_ticket = active_ticket or latest_ticket
    serving_ticket = get_serving_ticket()
    position = get_customer_position(display_ticket) if display_ticket else None
    queue_settings = get_queue_settings()
    average_service_minutes = get_average_service_minutes()

    context = {
        "active_ticket": active_ticket,
        "display_ticket": display_ticket,
        "can_take_ticket": active_ticket is None and queue_settings.is_open,
        "serving_ticket": serving_ticket,
        "serving_is_you": (
            serving_ticket is not None
            and serving_ticket.customer_id == request.user.id
        ),
        "waiting_count": QueueTicket.objects.filter(
            status=QueueTicket.WAITING
        ).count(),
        "position": position,
        "estimated_wait_minutes": get_estimated_wait_minutes(
            position, average_service_minutes
        ),
        "queue_open": queue_settings.is_open,
        "announcement": queue_settings.announcement,
    }
    return render(request, "queue_app/customer_dashboard.html", context)


@role_required("customer")
@require_POST
def take_ticket(request):
    """Create a new ticket safely, even if the user clicks twice."""
    with transaction.atomic():
        queue_settings = get_queue_settings()
        if not queue_settings.is_open:
            messages.warning(
                request,
                "The queue is currently closed. Please try again later.",
            )
            return redirect("customer_dashboard")

        # Lock this user's row so two requests cannot create two tickets.
        locked_user = User.objects.select_for_update().get(pk=request.user.pk)
        existing_ticket = (
            QueueTicket.objects.filter(
                customer=locked_user,
                status__in=ACTIVE_STATUSES,
            )
            .order_by("id")
            .first()
        )

        if existing_ticket:
            messages.warning(
                request,
                f"You already have active ticket {existing_ticket.queue_number}.",
            )
        else:
            ticket = QueueTicket.objects.create(customer=locked_user)
            messages.success(
                request,
                f"Your queue number is {ticket.queue_number}. Please wait for it to be called.",
            )

    return redirect("customer_dashboard")


@role_required("customer")
@require_POST
def cancel_ticket(request):
    """Let a customer cancel their own waiting ticket."""
    with transaction.atomic():
        ticket = (
            QueueTicket.objects.select_for_update()
            .filter(customer=request.user, status=QueueTicket.WAITING)
            .order_by("id")
            .first()
        )

        if not ticket:
            messages.warning(
                request,
                "You do not have a waiting ticket to cancel.",
            )
        else:
            ticket.status = QueueTicket.CANCELLED
            ticket.finished_at = timezone.now()
            ticket.save(update_fields=["status", "finished_at"])
            messages.success(
                request,
                f"Ticket {ticket.queue_number} was cancelled.",
            )

    return redirect("customer_dashboard")


@role_required("customer")
@require_GET
def customer_status_api(request):
    """JSON data used by customer.js for automatic updates."""
    serving_ticket = get_serving_ticket()
    active_ticket = get_active_ticket(request.user)
    latest_ticket = (
        QueueTicket.objects.filter(customer=request.user)
        .order_by("-id")
        .first()
    )
    display_ticket = active_ticket or latest_ticket
    position = get_customer_position(display_ticket) if display_ticket else None
    queue_settings = get_queue_settings()
    average_service_minutes = get_average_service_minutes()

    my_ticket = None
    if display_ticket:
        my_ticket = {
            "queue_number": display_ticket.queue_number,
            "status": display_ticket.status,
            "status_display": display_ticket.get_status_display(),
            "position": position,
            "estimated_wait_minutes": get_estimated_wait_minutes(
                position, average_service_minutes
            ),
            "is_active": display_ticket.status in ACTIVE_STATUSES,
            "created_at": format_local_time(display_ticket.created_at),
        }

    current_serving = None
    if serving_ticket:
        current_serving = {
            "queue_number": serving_ticket.queue_number,
            "is_you": serving_ticket.customer_id == request.user.id,
        }

    return JsonResponse(
        {
            "current_serving": current_serving,
            "waiting_count": QueueTicket.objects.filter(
                status=QueueTicket.WAITING
            ).count(),
            "my_ticket": my_ticket,
            "can_take_ticket": active_ticket is None and queue_settings.is_open,
            "queue_open": queue_settings.is_open,
            "announcement": queue_settings.announcement,
            "average_service_minutes": average_service_minutes,
            "last_updated": format_local_time(timezone.now(), "%I:%M:%S %p"),
        }
    )


# ---------------------------------------------------------------------------
# Staff pages
# ---------------------------------------------------------------------------

@role_required("staff")
def staff_dashboard(request):
    waiting_tickets = (
        QueueTicket.objects.filter(status=QueueTicket.WAITING)
        .select_related("customer")
        .order_by("id")
    )
    start, end = local_today_range()
    queue_settings = get_queue_settings()
    recent_skipped = (
        QueueTicket.objects.filter(
            status=QueueTicket.SKIPPED,
            finished_at__gte=start,
            finished_at__lt=end,
        )
        .select_related("customer")
        .order_by("-finished_at")[:10]
    )

    context = {
        "serving_ticket": get_serving_ticket(),
        "waiting_tickets": waiting_tickets,
        "waiting_count": waiting_tickets.count(),
        "served_today": QueueTicket.objects.filter(
            status=QueueTicket.SERVED,
            finished_at__gte=start,
            finished_at__lt=end,
        ).count(),
        "skipped_today": QueueTicket.objects.filter(
            status=QueueTicket.SKIPPED,
            finished_at__gte=start,
            finished_at__lt=end,
        ).count(),
        "recent_skipped": recent_skipped,
        "average_service_minutes": get_average_service_minutes(),
        "queue_open": queue_settings.is_open,
        "announcement": queue_settings.announcement,
    }
    return render(request, "queue_app/staff_dashboard.html", context)


@role_required("staff")
@require_POST
def call_next_customer(request):
    """Move the oldest waiting ticket to Serving.

    The transaction and row locks make sure two staff devices cannot call
    two different customers at the same time.
    """
    with transaction.atomic():
        active_tickets = list(
            QueueTicket.objects.select_for_update()
            .filter(status__in=ACTIVE_STATUSES)
            .order_by("id")
        )
        current = next(
            (ticket for ticket in active_tickets if ticket.status == QueueTicket.SERVING),
            None,
        )

        if current:
            messages.warning(
                request,
                f"Ticket {current.queue_number} is still being served. "
                "Mark it served or skipped before calling the next customer.",
            )
        else:
            waiting = [
                ticket
                for ticket in active_tickets
                if ticket.status == QueueTicket.WAITING
            ]
            if not waiting:
                messages.info(request, "There are no waiting customers.")
            else:
                next_ticket = waiting[0]
                next_ticket.status = QueueTicket.SERVING
                next_ticket.called_at = timezone.now()
                next_ticket.finished_at = None
                next_ticket.save(update_fields=["status", "called_at", "finished_at"])
                messages.success(
                    request,
                    f"Now serving {next_ticket.queue_number}.",
                )

    return redirect("staff_dashboard")


@role_required("staff")
@require_POST
def finish_ticket(request):
    """Mark the current ticket as served or skipped."""
    ticket_id = request.POST.get("ticket_id", "").strip()
    action = request.POST.get("action")

    if action not in [QueueTicket.SERVED, QueueTicket.SKIPPED]:
        messages.error(request, "Please choose a valid action.")
        return redirect("staff_dashboard")

    if not ticket_id.isdigit():
        messages.error(request, "The selected ticket is not valid.")
        return redirect("staff_dashboard")

    with transaction.atomic():
        ticket = (
            QueueTicket.objects.select_for_update()
            .filter(pk=int(ticket_id))
            .first()
        )

        if not ticket:
            messages.error(request, "That ticket no longer exists.")
        elif ticket.status != QueueTicket.SERVING:
            messages.warning(
                request,
                "Only the customer who is currently being served can be updated.",
            )
        else:
            ticket.status = action
            ticket.finished_at = timezone.now()
            ticket.save(update_fields=["status", "finished_at"])
            messages.success(
                request,
                f"Ticket {ticket.queue_number} marked as {ticket.get_status_display().lower()}.",
            )

    return redirect("staff_dashboard")


@role_required("staff")
@require_POST
def recall_ticket(request):
    """Put a skipped ticket back into the waiting queue."""
    ticket_id = request.POST.get("ticket_id", "").strip()

    if not ticket_id.isdigit():
        messages.error(request, "The selected ticket is not valid.")
        return redirect("staff_dashboard")

    with transaction.atomic():
        ticket = (
            QueueTicket.objects.select_for_update()
            .filter(pk=int(ticket_id))
            .first()
        )

        if not ticket:
            messages.error(request, "That ticket no longer exists.")
        elif ticket.status != QueueTicket.SKIPPED:
            messages.warning(
                request,
                "Only skipped tickets can be returned to the queue.",
            )
        else:
            ticket.status = QueueTicket.WAITING
            ticket.called_at = None
            ticket.finished_at = None
            ticket.save(update_fields=["status", "called_at", "finished_at"])
            messages.success(
                request,
                f"Ticket {ticket.queue_number} is waiting again.",
            )

    return redirect("staff_dashboard")


@role_required("staff")
@require_GET
def staff_queue_api(request):
    """JSON data used by staff.js for automatic updates."""
    serving_ticket = get_serving_ticket()
    waiting_tickets = (
        QueueTicket.objects.filter(status=QueueTicket.WAITING)
        .select_related("customer")
        .order_by("id")
    )
    start, end = local_today_range()
    queue_settings = get_queue_settings()
    recent_skipped = (
        QueueTicket.objects.filter(
            status=QueueTicket.SKIPPED,
            finished_at__gte=start,
            finished_at__lt=end,
        )
        .select_related("customer")
        .order_by("-finished_at")[:10]
    )

    serving = None
    if serving_ticket:
        serving = {
            "id": serving_ticket.id,
            "queue_number": serving_ticket.queue_number,
            "customer": customer_name(serving_ticket.customer),
            "status": serving_ticket.status,
            "called_at": format_local_time(serving_ticket.called_at),
        }

    return JsonResponse(
        {
            "serving": serving,
            "waiting": [
                {
                    "id": ticket.id,
                    "queue_number": ticket.queue_number,
                    "customer": customer_name(ticket.customer),
                    "created_at": format_local_time(ticket.created_at),
                }
                for ticket in waiting_tickets
            ],
            "recent_skipped": [
                {
                    "id": ticket.id,
                    "queue_number": ticket.queue_number,
                    "customer": customer_name(ticket.customer),
                    "skipped_at": format_local_time(ticket.finished_at),
                }
                for ticket in recent_skipped
            ],
            "waiting_count": waiting_tickets.count(),
            "served_today": QueueTicket.objects.filter(
                status=QueueTicket.SERVED,
                finished_at__gte=start,
                finished_at__lt=end,
            ).count(),
            "skipped_today": QueueTicket.objects.filter(
                status=QueueTicket.SKIPPED,
                finished_at__gte=start,
                finished_at__lt=end,
            ).count(),
            "average_service_minutes": get_average_service_minutes(),
            "queue_open": queue_settings.is_open,
            "announcement": queue_settings.announcement,
            "last_updated": format_local_time(timezone.now(), "%I:%M:%S %p"),
        }
    )


# ---------------------------------------------------------------------------
# Admin pages
# ---------------------------------------------------------------------------

@role_required("admin")
def admin_dashboard(request):
    form = AdminUserCreateForm()

    if request.method == "POST":
        form = AdminUserCreateForm(request.POST)
        if form.is_valid():
            new_user = form.save()
            role_name = "Staff" if new_user.is_staff else "Customer"
            messages.success(
                request,
                f"{role_name} account '{new_user.username}' was created.",
            )
            return redirect("admin_dashboard")
        messages.error(request, "Please correct the errors in the account form.")

    start, end = local_today_range()
    queue_settings = get_queue_settings()
    tickets_today = QueueTicket.objects.filter(
        created_at__gte=start,
        created_at__lt=end,
    )

    context = {
        "form": form,
        "queue_form": QueueSettingsForm(instance=queue_settings),
        "queue_settings": queue_settings,
        "announcement": queue_settings.announcement,
        "all_users": User.objects.order_by("-date_joined"),
        "recent_tickets": (
            QueueTicket.objects.select_related("customer")
            .order_by("-id")[:100]
        ),
        "stats": {
            "total_today": tickets_today.count(),
            "waiting_now": QueueTicket.objects.filter(
                status=QueueTicket.WAITING
            ).count(),
            "serving_now": QueueTicket.objects.filter(
                status=QueueTicket.SERVING
            ).count(),
            "served_today": QueueTicket.objects.filter(
                status=QueueTicket.SERVED,
                finished_at__gte=start,
                finished_at__lt=end,
            ).count(),
            "skipped_today": QueueTicket.objects.filter(
                status=QueueTicket.SKIPPED,
                finished_at__gte=start,
                finished_at__lt=end,
            ).count(),
        },
    }
    return render(request, "queue_app/admin_dashboard.html", context)


@role_required("admin")
@require_POST
def toggle_user_active(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)

    if target_user.pk == request.user.pk:
        messages.error(request, "You cannot deactivate your own account.")
    elif target_user.is_superuser:
        messages.error(request, "Superuser accounts cannot be deactivated here.")
    else:
        target_user.is_active = not target_user.is_active
        target_user.save(update_fields=["is_active"])
        state = "active" if target_user.is_active else "inactive"
        messages.success(
            request,
            f"Account '{target_user.username}' is now {state}.",
        )

    return redirect("admin_dashboard")


@role_required("admin")
@require_POST
def update_queue_settings(request):
    """Open or close the queue and update the dashboard announcement."""
    queue_settings = get_queue_settings()
    form = QueueSettingsForm(request.POST, instance=queue_settings)

    if form.is_valid():
        form.save()
        state = "open" if queue_settings.is_open else "closed"
        messages.success(
            request,
            f"Queue settings saved. The queue is now {state}.",
        )
    else:
        messages.error(request, "Please correct the queue settings.")

    return redirect("admin_dashboard")
