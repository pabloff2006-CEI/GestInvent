
document.addEventListener("DOMContentLoaded", () => {
    const pickers = document.querySelectorAll("[data-location-picker]");

    pickers.forEach((picker, index) => {
        const select = picker.querySelector("select");

        if (!select) {
            return;
        }

        const label = picker.previousElementSibling;
        const panelId = `location-picker-panel-${index}`;
        const triggerId = `${select.id}-trigger`;

        const trigger = document.createElement("button");
        trigger.type = "button";
        trigger.id = triggerId;
        trigger.className = "location-picker__trigger";
        trigger.setAttribute("aria-expanded", "false");
        trigger.setAttribute("aria-controls", panelId);
        trigger.textContent = "Selecciona una localización";

        if (label?.tagName === "LABEL") {
            if (!label.id) {
                label.id = `${select.id}-label`;
            }

            label.htmlFor = triggerId;
            trigger.setAttribute("aria-labelledby", label.id);
        }

        const panel = document.createElement("div");
        panel.className = "location-picker__panel";
        panel.id = panelId;
        panel.hidden = true;

        const search = document.createElement("input");
        search.type = "search";
        search.className = "location-picker__search";
        search.placeholder = "Buscar por código o descripción...";
        search.setAttribute("aria-label", "Buscar localizaciones");

        const groupsContainer = document.createElement("div");
        groupsContainer.className = "location-picker__groups";

        panel.append(search, groupsContainer);
        picker.append(trigger, panel);

        const groups = [];

        Array.from(select.children).forEach((element) => {
            if (element.tagName !== "OPTGROUP") {
                return;
            }

            const group = document.createElement("section");
            group.className = "location-picker__group";

            const heading = document.createElement("h3");
            heading.className = "location-picker__group-title";
            heading.textContent = element.label;

            const optionsContainer = document.createElement("div");
            optionsContainer.className = "location-picker__options";

            Array.from(element.children).forEach((option) => {
                const button = document.createElement("button");
                button.type = "button";
                button.className = "location-picker__option";
                button.textContent = option.textContent;
                button.dataset.value = option.value;
                button.setAttribute("aria-pressed", "false");

                button.addEventListener("click", () => {
                    select.value = option.value;

                    select.dispatchEvent(new Event("change", {
                        bubbles: true,
                    }));

                    closePanel();
                    trigger.focus();
                });

                optionsContainer.append(button);
            });

            group.append(heading, optionsContainer);
            groupsContainer.append(group);

            groups.push({
                element: group,
                heading: element.label.toLowerCase(),
                options: Array.from(optionsContainer.children),
            });
        });

        function updateSelection() {
            const selectedOption = select.selectedOptions[0];

            trigger.textContent = selectedOption?.value
                ? selectedOption.textContent
                : "Selecciona una localización";

            groups.forEach((group) => {
                group.options.forEach((button) => {
                    const selected = button.dataset.value === select.value;

                    button.classList.toggle(
                        "location-picker__option--selected",
                        selected
                    );

                    button.setAttribute("aria-pressed", String(selected));
                });
            });
        }

        function openPanel() {
            panel.hidden = false;
            trigger.setAttribute("aria-expanded", "true");

            search.value = "";
            filterOptions("");

            search.focus();
        }

        function closePanel() {
            panel.hidden = true;
            trigger.setAttribute("aria-expanded", "false");
        }

        function filterOptions(query) {
            const normalizedQuery = query.trim().toLowerCase();

            groups.forEach((group) => {
                const groupMatches = group.heading.includes(normalizedQuery);
                let visibleOptions = 0;

                group.options.forEach((button) => {
                    const optionMatches = button.textContent
                        .toLowerCase()
                        .includes(normalizedQuery);

                    const visible = (
                        !normalizedQuery ||
                        groupMatches ||
                        optionMatches
                    );

                    button.hidden = !visible;

                    if (visible) {
                        visibleOptions++;
                    }
                });

                group.element.hidden = visibleOptions === 0;
            });
        }

        trigger.addEventListener("click", () => {
            if (panel.hidden) {
                openPanel();
            } else {
                closePanel();
            }
        });

        search.addEventListener("input", () => {
            filterOptions(search.value);
        });

        select.addEventListener("change", updateSelection);

        document.addEventListener("click", (event) => {
            if (!picker.contains(event.target)) {
                closePanel();
            }
        });

        picker.addEventListener("focusout", (event) => {
            if (!picker.contains(event.relatedTarget)) {
                closePanel();
            }
        });

        picker.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && !panel.hidden) {
                closePanel();
                trigger.focus();
            }
        });

        select.classList.add("location-picker__native--enhanced");
        select.setAttribute("aria-hidden", "true");
        select.tabIndex = -1;

        updateSelection();
    });
});
