
document.addEventListener("DOMContentLoaded", () => {
    const triggers = document.querySelectorAll(
        "[data-location-trigger]"
    );

    const panels = document.querySelectorAll(
        "[data-location-panel]"
    );

    triggers.forEach((trigger) => {
        trigger.addEventListener("click", () => {
            const locationId = trigger.dataset.locationTrigger;
            const selectedPanel = document.getElementById(
                `warehouse-location-${locationId}`
            );

            const isSelected =
                trigger.getAttribute("aria-expanded") === "true";

            triggers.forEach((item) => {
                item.classList.remove("warehouse-map__location--selected");
                item.setAttribute("aria-expanded", "false");
            });

            panels.forEach((panel) => {
                panel.hidden = true;
                panel.classList.remove("warehouse-map__detail--visible");
            });

            if (isSelected || !selectedPanel) {
                return;
            }

            trigger.classList.add("warehouse-map__location--selected");
            trigger.setAttribute("aria-expanded", "true");

            selectedPanel.hidden = false;

            requestAnimationFrame(() => {
                selectedPanel.classList.add(
                    "warehouse-map__detail--visible"
                );
            });
        });
    });
});
