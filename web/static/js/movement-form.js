
document.addEventListener("DOMContentLoaded", () => {
    const form = document.querySelector(".movement-form__form");

    if (!form) {
        return;
    }

    const movementType = form.querySelector("#id_movement_type");
    const linesContainer = form.querySelector(".movement-form__lines");
    const addButton = form.querySelector(".movement-form__add-line");
    const emptyTemplate = form.querySelector("#movement-empty-form");
    const totalForms = form.querySelector('input[name$="-TOTAL_FORMS"]');

    if (!movementType || !linesContainer || !addButton || !emptyTemplate || !totalForms) {
        return;
    }

    const fieldVisibility = {
        ENTRY: ["destination"],
        EXIT: ["origin"],
        TRANSFER: ["origin", "destination"],
        ADJUSTMENT: ["location", "adjustment_direction"],
    };

    const updateFields = () => {
        const visibleFields = fieldVisibility[movementType.value] || [];

        linesContainer.querySelectorAll("[data-movement-line]").forEach((line) => {
            line.querySelectorAll("[data-movement-field]").forEach((field) => {
                const visible = visibleFields.includes(field.dataset.movementField);

                field.hidden = !visible;

                const input = field.querySelector("select, input");

                if (input) {
                    input.required = visible;
                }
            });
        });
    };

    const addLine = () => {
        const index = Number(totalForms.value);

        const html = emptyTemplate.innerHTML.replaceAll(
            "__prefix__",
            index
        );

        linesContainer.insertAdjacentHTML("beforeend", html);

        totalForms.value = index + 1;

        updateFields();
    };

    const removeLine = (button) => {
        const line = button.closest("[data-movement-line]");

        if (!line) {
            return;
        }

        const deleteInput = line.querySelector('input[name$="-DELETE"]');

        if (deleteInput) {
            deleteInput.checked = true;
            line.hidden = true;
        }
    };

    addButton.addEventListener("click", addLine);

    linesContainer.addEventListener("click", (event) => {
        const removeButton = event.target.closest(".movement-form__remove-line");

        if (removeButton) {
            removeLine(removeButton);
        }
    });

    movementType.addEventListener("change", updateFields);

    updateFields();
});
