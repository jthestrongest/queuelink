document.addEventListener("DOMContentLoaded", function () {
    const toggles = document.querySelectorAll(".password-toggle");

    toggles.forEach(function (toggle) {
        const input = document.getElementById(toggle.dataset.target);
        if (!input) {
            return;
        }

        toggle.addEventListener("click", function () {
            const showPassword = input.type === "password";
            input.type = showPassword ? "text" : "password";
            toggle.setAttribute(
                "aria-label",
                showPassword ? "Hide password" : "Show password"
            );
            toggle.setAttribute(
                "title",
                showPassword ? "Hide password" : "Show password"
            );
            toggle.setAttribute("aria-pressed", String(showPassword));
        });
    });
});
