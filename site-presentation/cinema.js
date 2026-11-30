// Public page motion. The default layout is fully visible without JavaScript.
const root = document.documentElement;
const systemMotion = matchMedia("(prefers-reduced-motion: reduce)");
const activeEffects = new Set();
const seen = new WeakSet();
const motionEnabled = () =>
  !systemMotion.matches && !root.classList.contains("motion-paused") && !document.hidden;

const entranceFrames = {
  line: [{ transform: "translateY(108%)" }, { transform: "translateY(0)" }],
  image: [{ opacity: 0.7, transform: "scale(1.035)" }, { opacity: 1, transform: "scale(1)" }],
  default: [{ opacity: 0.5, transform: "translateY(14px)" }, { opacity: 1, transform: "translateY(0)" }],
};

function reveal(element, delay = 0, style = "default") {
  if (!motionEnabled() || seen.has(element) || typeof element.animate !== "function") return;
  const effect = element.animate(entranceFrames[style] || entranceFrames.default, {
    duration: style === "image" ? 820 : 560,
    delay,
    easing: "cubic-bezier(.22,.75,.23,1)",
    fill: "backwards",
  });
  seen.add(element);
  activeEffects.add(effect);
  effect.finished.catch(() => {}).finally(() => activeEffects.delete(effect));
}

function stopIfPaused() {
  if (motionEnabled()) return;
  for (const effect of activeEffects) effect.cancel();
  document.querySelectorAll(".is-tracing").forEach(element => element.classList.remove("is-tracing"));
}

requestAnimationFrame(() => {
  let copyIndex = 0;
  for (const element of document.querySelectorAll("[data-rx-entrance]")) {
    const style = element.dataset.rxEntrance;
    reveal(element, style === "image" ? 0 : copyIndex++ * 72, style);
  }
});

if ("IntersectionObserver" in window) {
  const observer = new IntersectionObserver(entries => {
    let index = 0;
    for (const { isIntersecting, target } of entries) {
      if (!isIntersecting) continue;
      if (target.hasAttribute("data-rx-trace")) {
        if (motionEnabled()) target.classList.add("is-tracing");
      } else {
        reveal(target, Math.min(index++, 3) * 60);
      }
      observer.unobserve(target);
    }
  }, { threshold: 0.17 });
  document.querySelectorAll("[data-rx-reveal], [data-rx-trace]").forEach(element => observer.observe(element));
}

for (const link of document.querySelectorAll("[data-rx-fill]")) {
  link.addEventListener("pointerenter", event => {
    const box = link.getBoundingClientRect();
    const origin = event.clientX - box.left < box.width / 2 ? "left" : "right";
    link.style.setProperty("--rh-fill-from", origin);
  }, { passive: true });
}

function connectCapView() {
  const frame = document.querySelector("[data-rx-cap]");
  const button = document.querySelector("[data-rx-cap-toggle]");
  if (!frame || !button) return;
  const shell = frame.querySelector("[data-cap-shell]");
  const array = frame.querySelector("[data-cap-array]");
  if (!shell || !array) return;

  array.setAttribute("aria-hidden", "true");
  array.addEventListener("load", () => { button.hidden = false; }, { once: true });
  array.hidden = false;
  if (array.complete && array.naturalWidth) button.hidden = false;

  button.addEventListener("click", () => {
    const showArray = frame.classList.toggle("is-array");
    button.setAttribute("aria-pressed", String(showArray));
    shell.setAttribute("aria-hidden", String(showArray));
    array.setAttribute("aria-hidden", String(!showArray));
  });
}

connectCapView();
systemMotion.addEventListener("change", stopIfPaused);
document.addEventListener("visibilitychange", stopIfPaused);
document.addEventListener("rexzen-motion-change", stopIfPaused);
new MutationObserver(stopIfPaused).observe(root, { attributes: true, attributeFilter: ["class"] });
