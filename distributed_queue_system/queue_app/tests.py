from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import QueueSettings, QueueTicket


class QueueSystemTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username="customer1",
            password="StrongPass!234",
        )
        self.customer2 = User.objects.create_user(
            username="customer2",
            password="StrongPass!234",
        )
        self.staff = User.objects.create_user(
            username="staff1",
            password="StrongPass!234",
            is_staff=True,
        )
        self.admin = User.objects.create_superuser(
            username="admin1",
            email="admin@example.com",
            password="StrongPass!234",
        )

    def test_queue_numbers_are_created_in_order(self):
        first = QueueTicket.objects.create(customer=self.customer)
        second = QueueTicket.objects.create(customer=self.customer2)

        self.assertEqual(first.queue_number, f"Q{first.pk:03d}")
        self.assertEqual(second.queue_number, f"Q{second.pk:03d}")
        self.assertNotEqual(first.queue_number, second.queue_number)

    def test_customer_can_take_only_one_active_ticket(self):
        self.client.force_login(self.customer)

        first_response = self.client.post(reverse("take_ticket"))
        self.assertRedirects(first_response, reverse("customer_dashboard"))
        self.assertEqual(
            QueueTicket.objects.filter(customer=self.customer).count(),
            1,
        )

        self.client.post(reverse("take_ticket"))
        self.assertEqual(
            QueueTicket.objects.filter(customer=self.customer).count(),
            1,
        )

    def test_queue_roles_cannot_open_other_dashboards(self):
        self.client.force_login(self.customer)
        self.assertEqual(
            self.client.get(reverse("staff_dashboard")).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse("admin_dashboard")).status_code,
            403,
        )

        self.client.force_login(self.staff)
        self.assertEqual(
            self.client.get(reverse("customer_dashboard")).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse("admin_dashboard")).status_code,
            403,
        )

        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get(reverse("admin_dashboard")).status_code,
            200,
        )

    def test_staff_can_call_one_customer_at_a_time(self):
        first = QueueTicket.objects.create(customer=self.customer)
        second = QueueTicket.objects.create(customer=self.customer2)
        self.client.force_login(self.staff)

        response = self.client.post(reverse("call_next_customer"), follow=True)
        self.assertContains(response, f"Now serving {first.queue_number}")
        first.refresh_from_db()
        self.assertEqual(first.status, QueueTicket.SERVING)

        response = self.client.post(reverse("call_next_customer"), follow=True)
        self.assertContains(response, "is still being served")
        second.refresh_from_db()
        self.assertEqual(second.status, QueueTicket.WAITING)

        response = self.client.post(
            reverse("finish_ticket"),
            {"ticket_id": first.id, "action": "served"},
            follow=True,
        )
        self.assertContains(response, "marked as served")
        first.refresh_from_db()
        self.assertEqual(first.status, QueueTicket.SERVED)
        self.assertIsNotNone(first.finished_at)

        response = self.client.post(reverse("call_next_customer"), follow=True)
        self.assertContains(response, f"Now serving {second.queue_number}")
        second.refresh_from_db()
        self.assertEqual(second.status, QueueTicket.SERVING)

    def test_staff_can_skip_the_current_ticket(self):
        ticket = QueueTicket.objects.create(customer=self.customer)
        ticket.status = QueueTicket.SERVING
        ticket.called_at = timezone.now()
        ticket.save(update_fields=["status", "called_at"])
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("finish_ticket"),
            {"ticket_id": ticket.id, "action": "skipped"},
            follow=True,
        )

        self.assertContains(response, "marked as skipped")
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, QueueTicket.SKIPPED)

    def test_customer_status_api_returns_own_ticket(self):
        ticket = QueueTicket.objects.create(customer=self.customer)
        self.client.force_login(self.customer)

        response = self.client.get(reverse("customer_status_api"))

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["my_ticket"]["queue_number"], ticket.queue_number)
        self.assertTrue(data["can_take_ticket"] is False)
        self.assertEqual(data["waiting_count"], 1)

    def test_staff_queue_api_requires_staff_role(self):
        url = reverse("staff_queue_api")

        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_login(self.staff)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("waiting", response.json())

    def test_admin_can_create_customer_and_staff_accounts(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("admin_dashboard"),
            {
                "username": "newstaff",
                "role": "staff",
                "password1": "AnotherPass!234",
                "password2": "AnotherPass!234",
            },
            follow=True,
        )

        self.assertContains(response, "was created")
        new_user = User.objects.get(username="newstaff")
        self.assertTrue(new_user.is_staff)
        self.assertFalse(new_user.is_superuser)

    def test_admin_can_deactivate_and_activate_an_account(self):
        self.client.force_login(self.admin)

        self.client.post(
            reverse("toggle_user_active", args=[self.customer.id])
        )
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_active)

        self.client.post(
            reverse("toggle_user_active", args=[self.customer.id])
        )
        self.customer.refresh_from_db()
        self.assertTrue(self.customer.is_active)

    def test_all_pages_render(self):
        ticket = QueueTicket.objects.create(customer=self.customer)
        ticket.status = QueueTicket.SERVING
        ticket.called_at = timezone.now()
        ticket.save(update_fields=["status", "called_at"])

        self.client.force_login(self.customer)
        self.assertEqual(
            self.client.get(reverse("customer_dashboard")).status_code,
            200,
        )

        self.client.force_login(self.staff)
        self.assertEqual(
            self.client.get(reverse("staff_dashboard")).status_code,
            200,
        )

        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get(reverse("admin_dashboard")).status_code,
            200,
        )

        self.client.logout()
        self.assertEqual(self.client.get(reverse("login")).status_code, 200)
        self.assertEqual(self.client.get(reverse("register")).status_code, 200)

    def test_public_registration_creates_customer_only(self):
        client = self.client
        response = client.post(
            reverse("register"),
            {
                "username": "walkin",
                "password1": "WalkInPass!234",
                "password2": "WalkInPass!234",
            },
        )

        self.assertRedirects(response, reverse("customer_dashboard"))
        user = User.objects.get(username="walkin")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)


class QueueFeatureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user(
            username="featurecustomer",
            password="StrongPass!234",
        )
        cls.staff = User.objects.create_user(
            username="featurestaff",
            password="StrongPass!234",
            is_staff=True,
        )
        cls.admin = User.objects.create_superuser(
            username="featureadmin",
            email="admin@example.com",
            password="StrongPass!234",
        )

    def test_customer_can_cancel_waiting_ticket(self):
        ticket = QueueTicket.objects.create(customer=self.customer)
        self.client.force_login(self.customer)

        response = self.client.post(reverse("cancel_ticket"), follow=True)

        self.assertContains(response, "was cancelled")
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, QueueTicket.CANCELLED)
        self.assertIsNotNone(ticket.finished_at)

        self.client.post(reverse("take_ticket"))
        self.assertEqual(
            QueueTicket.objects.filter(
                customer=self.customer,
                status=QueueTicket.WAITING,
            ).count(),
            1,
        )

    def test_customer_cannot_cancel_serving_ticket(self):
        ticket = QueueTicket.objects.create(customer=self.customer)
        ticket.status = QueueTicket.SERVING
        ticket.called_at = timezone.now()
        ticket.save(update_fields=["status", "called_at"])
        self.client.force_login(self.customer)

        response = self.client.post(reverse("cancel_ticket"), follow=True)

        self.assertContains(response, "do not have a waiting ticket")
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, QueueTicket.SERVING)

    def test_closed_queue_blocks_new_tickets(self):
        QueueSettings.objects.create(pk=1, is_open=False)
        self.client.force_login(self.customer)

        response = self.client.post(reverse("take_ticket"), follow=True)

        self.assertContains(response, "currently closed")
        self.assertEqual(QueueTicket.objects.count(), 0)

        api_data = self.client.get(reverse("customer_status_api")).json()
        self.assertFalse(api_data["queue_open"])
        self.assertFalse(api_data["can_take_ticket"])

    def test_staff_can_return_skipped_ticket_to_queue(self):
        ticket = QueueTicket.objects.create(customer=self.customer)
        ticket.status = QueueTicket.SKIPPED
        ticket.finished_at = timezone.now()
        ticket.save(update_fields=["status", "finished_at"])
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("recall_ticket"),
            {"ticket_id": ticket.id},
            follow=True,
        )

        self.assertContains(response, "is waiting again")
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, QueueTicket.WAITING)
        self.assertIsNone(ticket.called_at)
        self.assertIsNone(ticket.finished_at)

    def test_customer_api_includes_estimated_wait(self):
        QueueTicket.objects.create(customer=self.customer)
        self.client.force_login(self.customer)

        data = self.client.get(reverse("customer_status_api")).json()

        self.assertEqual(data["my_ticket"]["position"], 1)
        self.assertEqual(data["my_ticket"]["estimated_wait_minutes"], 5)

    def test_admin_can_close_queue_and_post_announcement(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("update_queue_settings"),
            {"announcement": "We are back at 1:00 PM."},
            follow=True,
        )

        self.assertContains(response, "Queue settings saved")
        self.assertContains(response, "We are back at 1:00 PM.")
        queue_settings = QueueSettings.load()
        self.assertFalse(queue_settings.is_open)
        self.assertEqual(queue_settings.announcement, "We are back at 1:00 PM.")
