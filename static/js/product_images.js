document.addEventListener("DOMContentLoaded", () => {
    const gallery = document.querySelector("[data-gallery]");
    if (!gallery) return;

    const track = gallery.querySelector("[data-gallery-track]");
    const thumbs = [...gallery.querySelectorAll(".gallery-thumb")];
    const mainImage = document.getElementById("main-image");

    thumbs.forEach((thumb) => {
        thumb.addEventListener("click", () => {
            if (mainImage) mainImage.src = thumb.dataset.src;
            thumbs.forEach((other) => other.classList.toggle("is-active", other === thumb));
        });
    });

    const prev = gallery.querySelector("[data-gallery-prev]");
    const next = gallery.querySelector("[data-gallery-next]");
    if (!prev || !next) return;

    const page = () => track.clientWidth + 12; 

    prev.addEventListener("click", () => track.scrollBy({ left: -page(), behavior: "smooth" }));
    next.addEventListener("click", () => track.scrollBy({ left: page(), behavior: "smooth" }));

    function updateButtons() {
        prev.disabled = track.scrollLeft <= 0;
        next.disabled = track.scrollLeft + track.clientWidth >= track.scrollWidth - 1;
    }

    track.addEventListener("scroll", updateButtons);
    updateButtons();
});