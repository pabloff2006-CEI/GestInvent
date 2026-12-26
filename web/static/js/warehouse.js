document.addEventListener("DOMContentLoaded", () => {
    const triggers = document.querySelectorAll(
        "[data-location-trigger]"
    );

    const panels = document.querySelectorAll(
        "[data-location-panel]"
    );

    const layout = document.querySelector(
        ".warehouse-map__layout"
    );

    const details = document.querySelector(
        ".warehouse-map__details"
    );

    if (!triggers.length || !layout || !details) {
        return;
    }

    triggers.forEach((trigger) => {
        trigger.addEventListener("click", () => {
            const locationId = trigger.dataset.locationTrigger;

            const selectedPanel = document.getElementById(
                `warehouse-location-${locationId}`
            );

            const isSelected =
                trigger.getAttribute("aria-expanded") === "true";

            triggers.forEach((item) => {
                item.classList.remove(
                    "warehouse-map__compartment--selected"
                );

                item.setAttribute("aria-expanded", "false");
            });

            panels.forEach((panel) => {
                panel.hidden = true;
                panel.classList.remove(
                    "warehouse-map__detail--visible"
                );
            });

            if (isSelected || !selectedPanel) {
                details.hidden = true;
                layout.classList.remove(
                    "warehouse-map__layout--details-visible"
                );

                return;
            }

            trigger.classList.add(
                "warehouse-map__compartment--selected"
            );

            trigger.setAttribute("aria-expanded", "true");

            details.hidden = false;
            selectedPanel.hidden = false;

            layout.classList.add(
                "warehouse-map__layout--details-visible"
            );

            requestAnimationFrame(() => {
                selectedPanel.classList.add(
                    "warehouse-map__detail--visible"
                );
            });
        });
    });
});