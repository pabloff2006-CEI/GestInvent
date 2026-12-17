
document.addEventListener("DOMContentLoaded", () => {
    const layout = document.querySelector(".management-layout");
    const sidebar = document.querySelector("#app-sidebar");
    const openButton = document.querySelector("#sidebar-open");
    const closeButton = document.querySelector("#sidebar-toggle");
    const overlay = document.querySelector("#sidebar-overlay");

    if (!layout || !sidebar || !openButton || !closeButton || !overlay) {
        return;
    }

    const mobileView = window.matchMedia("(max-width: 900px)");

    const setSidebarState = (isOpen) => {
        const shouldOpen = mobileView.matches && isOpen;

        layout.classList.toggle(
            "management-layout--sidebar-open",
            shouldOpen
        );

        openButton.setAttribute("aria-expanded", String(shouldOpen));
        closeButton.setAttribute("aria-expanded", String(shouldOpen));

        if (shouldOpen) {
            closeButton.focus();
        }
    };

    openButton.addEventListener("click", () => {
        setSidebarState(true);
    });

    closeButton.addEventListener("click", () => {
        setSidebarState(false);
        openButton.focus();
    });

    overlay.addEventListener("click", () => {
        setSidebarState(false);
        openButton.focus();
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && mobileView.matches) {
            setSidebarState(false);
            openButton.focus();
        }
    });

    sidebar.querySelectorAll("a").forEach((link) => {
        link.addEventListener("click", () => {
            if (mobileView.matches) {
                setSidebarState(false);
            }
        });
    });

    mobileView.addEventListener("change", () => {
        setSidebarState(false);
    });
});
