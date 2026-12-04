from django.conf import settings
from django.db import models


class QueueTicket(models.Model):
    """One customer's place in the queue."""

    WAITING = "waiting"
    SERVING = "serving"
    SERVED = "served"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (WAITING, "Waiting"),
        (SERVING, "Serving"),
        (SERVED, "Served"),
        (SKIPPED, "Skipped"),
        (CANCELLED, "Cancelled"),
    ]

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="queue_tickets",
    )
    # The database ID creates the number Q001, Q002, and so on.
    # unique=True prevents two tickets from having the same number.
    queue_number = models.CharField(
        max_length=10,
        unique=True,
        null=True,
        blank=True,
        editable=False,
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=WAITING,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    called_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["id"]
        indexes = [
            models.Index(fields=["status", "id"]),
        ]

    def save(self, *args, **kwargs):
        """Create the queue number after the database gives us an ID."""
        is_new = self._state.adding
        super().save(*args, **kwargs)

        if is_new and not self.queue_number:
            self.queue_number = f"Q{self.pk:03d}"
            super().save(update_fields=["queue_number"])

    def __str__(self):
        return f"{self.queue_number} - {self.customer.username} ({self.status})"


class QueueSettings(models.Model):
    """A single row of system-wide queue controls."""

    is_open = models.BooleanField(default=True, verbose_name="Queue is open")
    announcement = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Announcement message",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Queue settings"
        verbose_name_plural = "Queue settings"

    @classmethod
    def load(cls):
        settings_object, _ = cls.objects.get_or_create(pk=1)
        return settings_object

    def __str__(self):
        return "Queue is open" if self.is_open else "Queue is closed"
