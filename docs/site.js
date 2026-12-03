// Click any figure image to see it full size; click again or press Esc to close.
(function () {
  const lb = document.createElement("div"); lb.id = "lb";
  lb.innerHTML = '<img alt=""><p></p>'; document.body.appendChild(lb);
  const big = lb.querySelector("img"), cap = lb.querySelector("p");
  document.addEventListener("click", e => {
    const img = e.target.closest("figure img, img.zoom");
    if (img && !lb.contains(img)) {
      big.src = img.dataset.full || img.currentSrc || img.src; big.alt = img.alt;
      const fc = img.closest("figure") && img.closest("figure").querySelector("figcaption");
      cap.textContent = fc ? fc.textContent : img.alt;
      lb.classList.add("on"); return;
    }
    if (lb.contains(e.target)) lb.classList.remove("on");
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape") lb.classList.remove("on"); });
})();
