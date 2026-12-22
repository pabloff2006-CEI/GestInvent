
(() => {
    let pickerIndex = 0;

    function initializeLocationPickers(root = document) {
        const pickers = [];

        if (root.matches?.("[data-location-picker]")) {
            pickers.push(root);
        }

        pickers.push(
            ...root.querySelectorAll("[data-location-picker]")
        );

        pickers.forEach((picker) => {
            if (picker.dataset.locationPickerInitialized === "true") {
                return;
            }

            const select = picker.querySelector("select");

            if (!select) {
                return;
            }

            picker.dataset.locationPickerInitialized = "true";

            const label = picker.previousElementSibling;
            const panelId = `location-picker-panel-${pickerIndex++}`;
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

            function createGroup(labelText) {
                const group = document.createElement("section");
                group.className = "location-picker__group";

                const heading = document.createElement("h3");
                heading.className = "location-picker__group-title";
                heading.textContent = labelText;

                const optionsContainer = document.createElement("div");
                optionsContainer.className = "location-picker__options";

                group.append(heading, optionsContainer);
                groupsContainer.append(group);

                const groupData = {
                    element: group,
                    heading: labelText.toLowerCase(),
                    options: [],
                };

                groups.push(groupData);

                return groupData;
            }

            function addOption(option, group) {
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

                group.optionsContainer.append(button);

                group.options.push({
                    button,
                    option,
                });
            }

            Array.from(select.children).forEach((element) => {
                if (element.tagName === "OPTGROUP") {
                    const group = createGroup(element.label);
                    group.optionsContainer = group.element.querySelector(
                        ".location-picker__options"
                    );

                    Array.from(element.children).forEach((option) => {
                        addOption(option, group);
                    });

                    return;
                }

                if (element.tagName === "OPTION" && element.value) {
                    let group = groups.find(
                        (item) => item.heading === "localizaciones"
                    );

                    if (!group) {
                        group = createGroup("Localizaciones");
                        group.optionsContainer = group.element.querySelector(
                            ".location-picker__options"
                        );
                    }

                    addOption(element, group);
                }
            });

            function updateSelection() {
                const selectedOption = select.selectedOptions[0];

                trigger.textContent = selectedOption?.value
                    ? selectedOption.textContent
                    : "Selecciona una localización";

                groups.forEach((group) => {
                    group.options.forEach(({ button }) => {
                        const selected = button.dataset.value === select.value;

                        button.classList.toggle(
                            "location-picker__option--selected",
                            selected
                        );

                        button.setAttribute(
                            "aria-pressed",
                            String(selected)
                        );
                    });
                });
            }

            function filterOptions(query) {
                const normalizedQuery = query.trim().toLowerCase();

                groups.forEach((group) => {
                    const groupMatches = group.heading.includes(
                        normalizedQuery
                    );

                    let visibleOptions = 0;

                    group.options.forEach(({ button, option }) => {
                        const optionMatches = button.textContent
                            .toLowerCase()
                            .includes(normalizedQuery);

                        const available = (
                            !option.hidden &&
                            !option.disabled
                        );

                        const matchesSearch = (
                            !normalizedQuery ||
                            groupMatches ||
                            optionMatches
                        );

                        const visible = available && matchesSearch;

                        button.hidden = !visible;

                        if (visible) {
                            visibleOptions++;
                        }
                    });

                    group.element.hidden = visibleOptions === 0;
                });
            }

            function refreshOptions() {
                filterOptions(search.value);
                updateSelection();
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

            picker.addEventListener("location-picker:refresh", refreshOptions);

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

            refreshOptions();
        });
    }

    window.initializeLocationPickers = initializeLocationPickers;

    document.addEventListener("DOMContentLoaded", () => {
        initializeLocationPickers();
    });
})();
