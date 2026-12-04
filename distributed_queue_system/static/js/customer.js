document.addEventListener("DOMContentLoaded", function () {
    const dashboard = document.getElementById("customer-dashboard");
    if (!dashboard) {
        return;
    }

    const statusUrl = dashboard.dataset.statusUrl;
    const nowServingNumber = document.getElementById("now-serving-number");
    const nowServingMessage = document.getElementById("now-serving-message");
    const myStatus = document.getElementById("my-status");
    const myTicketNumber = document.getElementById("my-ticket-number");
    const myTicketMessage = document.getElementById("my-ticket-message");
    const takeTicketForm = document.getElementById("take-ticket-form");
    const cancelTicketForm = document.getElementById("cancel-ticket-form");
    const queueClosedNote = document.getElementById("queue-closed-note");
    const estimatedWait = document.getElementById("estimated-wait");
    const announcementBanner = document.getElementById("announcement-banner");
    const announcementText = document.getElementById("announcement-text");
    const waitingCount = document.getElementById("waiting-count");
    const lastUpdated = document.getElementById("last-updated");
    const connectionNote = document.getElementById("connection-note");

    let requestInFlight = false;

    function setStatus(status, label) {
        myStatus.className = "status-badge status-" + (status || "none");
        myStatus.textContent = label;
    }

    function updateAnnouncement(text) {
        if (!announcementBanner || !announcementText) {
            return;
        }

        announcementText.textContent = text || "";
        announcementBanner.hidden = !text;
    }

    function updateMyTicket(ticket, canTakeTicket, queueOpen) {
        if (!ticket) {
            myTicketNumber.textContent = "--";
            setStatus("none", "No ticket");
            myTicketMessage.textContent = queueOpen
                ? "You do not have a ticket yet. Click below to join the queue."
                : "The queue is currently closed. Please check back later.";
        } else {
            myTicketNumber.textContent = ticket.queue_number;
            setStatus(ticket.status, ticket.status_display);

            if (ticket.status === "waiting") {
                let message =
                    "You are number " +
                    ticket.position +
                    " in line.";
                if (ticket.estimated_wait_minutes) {
                    message +=
                        " Estimated wait: about " +
                        ticket.estimated_wait_minutes +
                        " minutes.";
                }
                myTicketMessage.textContent =
                    message + " Please wait for your number.";
            } else if (ticket.status === "serving") {
                myTicketMessage.textContent =
                    "It is your turn. Please proceed to the counter.";
            } else {
                myTicketMessage.textContent =
                    "This ticket is " +
                    ticket.status_display.toLowerCase() +
                    ". You can get a new number.";
            }
        }

        takeTicketForm.hidden = !canTakeTicket || !queueOpen;
        cancelTicketForm.hidden = !ticket || ticket.status !== "waiting";
        queueClosedNote.hidden = queueOpen;
        estimatedWait.textContent =
            ticket && ticket.estimated_wait_minutes
                ? "about " + ticket.estimated_wait_minutes + " min"
                : "--";
    }

    async function refreshCustomerStatus() {
        if (requestInFlight) {
            return;
        }

        requestInFlight = true;

        try {
            const response = await fetch(statusUrl, {
                method: "GET",
                headers: { Accept: "application/json" },
                cache: "no-store",
            });

            if (!response.ok) {
                throw new Error("Server returned " + response.status);
            }

            const data = await response.json();

            if (data.current_serving) {
                nowServingNumber.textContent =
                    data.current_serving.queue_number;
                nowServingMessage.textContent = data.current_serving.is_you
                    ? "It is your turn. Please proceed to the counter."
                    : "Please watch for your number.";
            } else {
                nowServingNumber.textContent = "--";
                nowServingMessage.textContent =
                    "No ticket is being served right now.";
            }

            waitingCount.textContent = data.waiting_count;
            lastUpdated.textContent = data.last_updated;
            connectionNote.textContent = "";
            updateAnnouncement(data.announcement);
            updateMyTicket(
                data.my_ticket,
                data.can_take_ticket,
                data.queue_open
            );
        } catch (error) {
            connectionNote.textContent =
                "Connection problem. Retrying automatically...";
        } finally {
            requestInFlight = false;
        }
    }

    refreshCustomerStatus();
    window.setInterval(refreshCustomerStatus, 4000);
});
