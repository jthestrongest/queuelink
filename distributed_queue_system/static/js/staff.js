document.addEventListener("DOMContentLoaded", function () {
    const dashboard = document.getElementById("staff-dashboard");
    if (!dashboard) {
        return;
    }

    const statusUrl = dashboard.dataset.statusUrl;
    const recallUrl = dashboard.dataset.recallUrl;
    const servingNumber = document.getElementById("serving-number");
    const servingCustomer = document.getElementById("serving-customer");
    const finishControls = document.getElementById("finish-controls");
    const currentTicketId = document.getElementById("current-ticket-id");
    const callNextButton = document.getElementById("call-next-btn");
    const waitingCount = document.getElementById("waiting-count");
    const waitingCountPill = document.getElementById("waiting-count-pill");
    const waitingTableBody = document.getElementById("waiting-table-body");
    const skippedTableBody = document.getElementById("skipped-table-body");
    const averageService = document.getElementById("average-service");
    const servedToday = document.getElementById("served-today");
    const skippedToday = document.getElementById("skipped-today");
    const announcementBanner = document.getElementById("announcement-banner");
    const announcementText = document.getElementById("announcement-text");
    const lastUpdated = document.getElementById("last-updated");
    const connectionNote = document.getElementById("connection-note");
    const csrfInput = dashboard.querySelector(
        "input[name='csrfmiddlewaretoken']"
    );
    const csrfToken = csrfInput ? csrfInput.value : "";

    let requestInFlight = false;

    function updateAnnouncement(text) {
        if (!announcementBanner || !announcementText) {
            return;
        }

        announcementText.textContent = text || "";
        announcementBanner.hidden = !text;
    }

    function makeCell(text, className) {
        const cell = document.createElement("td");
        cell.textContent = text;
        if (className) {
            cell.className = className;
        }
        return cell;
    }

    function makeRecallForm(ticketId) {
        const form = document.createElement("form");
        form.method = "post";
        form.action = recallUrl;
        form.className = "inline-form";

        const csrf = document.createElement("input");
        csrf.type = "hidden";
        csrf.name = "csrfmiddlewaretoken";
        csrf.value = csrfToken;
        form.appendChild(csrf);

        const ticketInput = document.createElement("input");
        ticketInput.type = "hidden";
        ticketInput.name = "ticket_id";
        ticketInput.value = ticketId;
        form.appendChild(ticketInput);

        const button = document.createElement("button");
        button.type = "submit";
        button.className = "btn btn-small btn-outline";
        button.textContent = "Return to Queue";
        form.appendChild(button);

        return form;
    }

    function showEmptyWaitingRow() {
        const row = document.createElement("tr");
        const cell = makeCell("No customers are waiting.", "empty-cell");
        cell.colSpan = 3;
        row.appendChild(cell);
        waitingTableBody.replaceChildren(row);
    }

    function renderWaitingTable(tickets) {
        if (!tickets.length) {
            showEmptyWaitingRow();
            return;
        }

        const rows = tickets.map(function (ticket) {
            const row = document.createElement("tr");
            row.appendChild(makeCell(ticket.queue_number, "strong-cell"));
            row.appendChild(makeCell(ticket.customer));
            row.appendChild(makeCell(ticket.created_at));
            return row;
        });

        waitingTableBody.replaceChildren(...rows);
    }

    function renderSkippedTable(tickets) {
        if (!skippedTableBody) {
            return;
        }

        if (!tickets.length) {
            const row = document.createElement("tr");
            const cell = makeCell(
                "No skipped tickets today.",
                "empty-cell"
            );
            cell.colSpan = 4;
            row.appendChild(cell);
            skippedTableBody.replaceChildren(row);
            return;
        }

        const rows = tickets.map(function (ticket) {
            const row = document.createElement("tr");
            row.appendChild(makeCell(ticket.queue_number, "strong-cell"));
            row.appendChild(makeCell(ticket.customer));
            row.appendChild(makeCell(ticket.skipped_at));
            const actionCell = document.createElement("td");
            actionCell.appendChild(makeRecallForm(ticket.id));
            row.appendChild(actionCell);
            return row;
        });

        skippedTableBody.replaceChildren(...rows);
    }

    async function refreshStaffQueue() {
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
            const serving = data.serving;

            if (serving) {
                servingNumber.textContent = serving.queue_number;
                servingCustomer.textContent = serving.customer;
                currentTicketId.value = serving.id;
                finishControls.hidden = false;
            } else {
                servingNumber.textContent = "--";
                servingCustomer.textContent = "No customer is being served.";
                currentTicketId.value = "";
                finishControls.hidden = true;
            }

            waitingCount.textContent = data.waiting_count;
            waitingCountPill.textContent = data.waiting_count;
            servedToday.textContent = data.served_today;
            skippedToday.textContent = data.skipped_today;
            averageService.textContent = data.average_service_minutes;
            lastUpdated.textContent = data.last_updated;
            connectionNote.textContent = "";

            updateAnnouncement(data.announcement);
            renderWaitingTable(data.waiting);
            renderSkippedTable(data.recent_skipped);
            callNextButton.disabled =
                Boolean(serving) || data.waiting_count === 0;
        } catch (error) {
            connectionNote.textContent =
                "Connection problem. Retrying automatically...";
        } finally {
            requestInFlight = false;
        }
    }

    refreshStaffQueue();
    window.setInterval(refreshStaffQueue, 4000);
});
