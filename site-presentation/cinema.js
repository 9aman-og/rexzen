// Short, optional entrances. Content never depends on motion or on JavaScript.
const root = document.documentElement;
const system = matchMedia("(prefers-reduced-motion: reduce)");
const active = new Set();
const seen = new WeakSet();
const enabled = () => !system.matches && !root.classList.contains("motion-paused") && !document.hidden;

function reveal(element, delay = 0) {
  if (!enabled() || seen.has(element) || typeof element.animate !== "function") return;
  seen.add(element);
  const effect = element.animate(
    [{ opacity: 0.48, transform: "translateY(15px)" }, { opacity: 1, transform: "translateY(0)" }],
    { duration: 510, delay, easing: "cubic-bezier(.22,.75,.23,1)", fill: "backwards" },
  );
  active.add(effect);
  effect.finished.catch(() => {}).finally(() => active.delete(effect));
}

function stopIfPaused() {
  if (enabled()) return;
  for (const effect of active) effect.cancel();
}

const first = [...document.querySelectorAll("[data-rx-entrance]")];
requestAnimationFrame(() => first.forEach((element, i) => reveal(element, i * 65)));
if ("IntersectionObserver" in window) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      reveal(entry.target);
      observer.unobserve(entry.target);
    }
  }, { threshold: 0.16 });
  document.querySelectorAll("[data-rx-reveal]").forEach(element => observer.observe(element));
}
system.addEventListener("change", stopIfPaused);
document.addEventListener("visibilitychange", stopIfPaused);
document.addEventListener("rexzen-motion-change", stopIfPaused);
new MutationObserver(stopIfPaused).observe(root, { attributes: true, attributeFilter: ["class"] });
