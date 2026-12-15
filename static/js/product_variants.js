document.addEventListener("DOMContentLoaded", () => {
    const dataElement = document.getElementById("variants-data");
    if (!dataElement) return;

    const variants = JSON.parse(dataElement.textContent);
    const inputs = [...document.querySelectorAll(".option-input")];
    const attributeIds = [...new Set(inputs.map((input) => input.dataset.attribute))];

    const priceEl = document.getElementById("variant-price");
    const oldPriceEl = document.getElementById("variant-old-price");
    const stockEl = document.getElementById("variant-stock");
    const variantIdEl = document.getElementById("variant-id");
    const buttonEl = document.getElementById("add-to-cart");
    const quantityInput = document.getElementById("quantity");

    function getSelection() {
        const selection = {};
        for (const id of attributeIds) {
            const checked = document.querySelector(`.option-input[data-attribute="${id}"]:checked`);
            if (checked) selection[id] = Number(checked.value);
        }
        return selection;
    }

    function matches(variant, selection) {
        return Object.entries(selection).every(([attribute, value]) => variant.values[attribute] === value);
    }

    function update() {
        const selection = getSelection();

        for (const input of inputs) {
            const trial = { ...selection, [input.dataset.attribute]: Number(input.value) };
            input.disabled = !variants.some((variant) => matches(variant, trial));
        }

                const allChosen = attributeIds.every((id) => id in selection);
        const variant = allChosen ? variants.find((v) => matches(v, selection)) : null;

        if (!variant) {
            variantIdEl.value = "";
            buttonEl.disabled = true;
            stockEl.textContent = "Choisissez vos options.";
            stockEl.classList.remove("is-available");
            oldPriceEl.hidden = true;
            quantityInput.disabled = true;
            quantityInput.value = 1;
            return;
        }

        variantIdEl.value = variant.id;
        priceEl.textContent = `${variant.best_price_display} $`;
        oldPriceEl.hidden = variant.best_price === variant.price;
        oldPriceEl.textContent = `${variant.price_display} $`;
        stockEl.classList.toggle("is-available", variant.stock > 0);
        quantityInput.max = variant.stock;
        quantityInput.disabled = variant.stock === 0;
        if (Number(quantityInput.value) > variant.stock) {
        quantityInput.value = Math.max(variant.stock, 1);
        }

        if (variant.stock > 0) {
            stockEl.textContent = `En stock (${variant.stock})`;
            buttonEl.disabled = false;
        } else {
            stockEl.textContent = "Rupture de stock";
            buttonEl.disabled = true;
        }
    }

    function selectDefaultVariant() {
        if (Object.keys(getSelection()).length > 0) return; // le navigateur a déjà restauré un choix
        const inStock = variants.filter((v) => v.stock > 0);
        const pool = inStock.length ? inStock : variants;
        const cheapest = [...pool].sort((a, b) => Number(a.best_price) - Number(b.best_price))[0];
        if (!cheapest) return;
        for (const [attribute, valueId] of Object.entries(cheapest.values)) {
            const input = document.querySelector(`.option-input[data-attribute="${attribute}"][value="${valueId}"]`);
            if (input) input.checked = true;
        }
    }

    inputs.forEach((input) => input.addEventListener("change", update));
    selectDefaultVariant();
    update();

    quantityInput.addEventListener("change", () => {
        const max = Number(quantityInput.max) || 1;
        let value = parseInt(quantityInput.value, 10) || 1;
        quantityInput.value = Math.min(Math.max(value, 1), max);
    });
});