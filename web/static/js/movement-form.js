
document.addEventListener("DOMContentLoaded", () => {
    const form = document.querySelector(".movement-form__form");

    if (!form) {
        return;
    }

    const movementType = form.querySelector("#id_movement_type");
    const linesContainer = form.querySelector(".movement-form__lines");
    const addButton = form.querySelector(".movement-form__add-line");
    const emptyTemplate = form.querySelector("#movement-empty-form");
    const totalForms = form.querySelector(
        'input[name$="-TOTAL_FORMS"]'
    );

    const availabilityElement = document.querySelector(
        "#stock-availability-data"
    );

    if (
        !movementType ||
        !linesContainer ||
        !addButton ||
        !emptyTemplate ||
        !totalForms ||
        !availabilityElement
    ) {
        return;
    }

    let stockAvailability = {};

    try {
        stockAvailability = JSON.parse(availabilityElement.textContent);
    } catch {
        console.error("No se ha podido leer la disponibilidad del stock.");
        return;
    }

    const fieldVisibility = {
        ENTRY: ["destination"],
        EXIT: ["origin"],
        TRANSFER: ["origin", "destination"],
        ADJUSTMENT: ["location", "adjustment_direction"],
    };

    function refreshLocationPicker(select) {
        const picker = select.closest("[data-location-picker]");

        if (picker) {
            picker.dispatchEvent(
                new CustomEvent("location-picker:refresh")
            );
        }
    }

    function updateOriginAvailability(line) {
        const productSelect = line.querySelector(
            'select[name$="-product"]'
        );

        const originSelect = line.querySelector(
            'select[name$="-origin"]'
        );

        if (!productSelect || !originSelect) {
            return;
        }

        const type = movementType.value;

        if (type !== "EXIT" && type !== "TRANSFER") {
            Array.from(originSelect.options).forEach((option) => {
                option.hidden = false;
            });

            refreshLocationPicker(originSelect);
            return;
        }

        const productId = productSelect.value;
        const availableLocations = productId
            ? stockAvailability[productId] || []
            : null;

        Array.from(originSelect.options).forEach((option) => {
            if (!option.value || !availableLocations) {
                option.hidden = false;
                return;
            }

            option.hidden = !availableLocations.includes(option.value);
        });

        if (
            originSelect.value &&
            originSelect.selectedOptions[0]?.hidden
        ) {
            originSelect.value = "";

            originSelect.dispatchEvent(
                new Event("change", { bubbles: true })
            );
        }

        refreshLocationPicker(originSelect);
    }

    function updateFields() {
        const type = movementType.value;
        const visibleFields = fieldVisibility[type] || [];

        linesContainer.querySelectorAll("[data-movement-line]").forEach(
            (line) => {
                line.querySelectorAll("[data-movement-field]").forEach(
                    (field) => {
                        const fieldName = field.dataset.movementField;
                        const visible = visibleFields.includes(fieldName);

                        field.hidden = !visible;

                        const input = field.querySelector("select, input");

                        if (input) {
                            input.required = visible;
                        }

                        const label = field.querySelector(
                            "[data-movement-label]"
                        );

                        if (label) {
                            if (
                                type === "ENTRY" &&
                                fieldName === "destination"
                            ) {
                                label.textContent = "Localización";
                            } else if (
                                type === "EXIT" &&
                                fieldName === "origin"
                            ) {
                                label.textContent = "Localización";
                            } else if (fieldName === "origin") {
                                label.textContent = "Localización de origen";
                            } else if (fieldName === "destination") {
                                label.textContent = "Localización de destino";
                            }
                        }
                    }
                );

                updateOriginAvailability(line);
            }
        );

        updateLineNumbers();
    }

    function updateLineNumbers() {
        const lines = linesContainer.querySelectorAll(
            "[data-movement-line]"
        );

        let number = 1;

        lines.forEach((line) => {
            if (line.hidden) {
                return;
            }

            const numberElement = line.querySelector(
                "[data-movement-number]"
            );

            if (numberElement) {
                numberElement.textContent = number;
            }

            number++;
        });
    }

    function addLine() {
        const index = Number(totalForms.value);

        const html = emptyTemplate.innerHTML.replaceAll(
            "__prefix__",
            index
        );

        linesContainer.insertAdjacentHTML("beforeend", html);

        totalForms.value = index + 1;

        const newLine = linesContainer.lastElementChild;

        if (newLine && window.initializeLocationPickers) {
            window.initializeLocationPickers(newLine);
        }

        updateFields();
    }

    function removeLine(button) {
        const line = button.closest("[data-movement-line]");

        if (!line) {
            return;
        }

        const deleteInput = line.querySelector(
            'input[name$="-DELETE"]'
        );

        if (deleteInput) {
            deleteInput.checked = true;
        }

        line.hidden = true;

        updateLineNumbers();
    }

    addButton.addEventListener("click", addLine);

    linesContainer.addEventListener("click", (event) => {
        const removeButton = event.target.closest(
            ".movement-form__remove-line"
        );

        if (removeButton) {
            removeLine(removeButton);
        }
    });

    linesContainer.addEventListener("change", (event) => {
        if (event.target.matches('select[name$="-product"]')) {
            const line = event.target.closest("[data-movement-line]");

            if (line) {
                updateOriginAvailability(line);
            }
        }
    });

    movementType.addEventListener("change", updateFields);

    linesContainer.querySelectorAll("[data-movement-line]").forEach(
        (line) => {
            const deleteInput = line.querySelector(
                'input[name$="-DELETE"]'
            );

            if (deleteInput?.checked) {
                line.hidden = true;
            }
        }
    );

    updateFields();
});
