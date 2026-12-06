"use strict";

const menu = document.getElementById("site-nav");
const toggle = document.querySelector(".nav-toggle");
function closeMenu() {
  menu.classList.remove("is-open");
  toggle.setAttribute("aria-expanded", "false");
}
toggle.addEventListener("click", () => {
  const opening = !menu.classList.contains("is-open");
  menu.classList.toggle("is-open", opening);
  toggle.setAttribute("aria-expanded", String(opening));
  if (opening) menu.querySelector("a").focus();
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && menu.classList.contains("is-open")) {
    closeMenu();
    toggle.focus();
  }
});
matchMedia("(min-width: 741px)").addEventListener("change", closeMenu);

const language = document.querySelector("[data-language]");
const languagePath = language.getAttribute("href");
function updateLanguageLink() {
  language.setAttribute("href", languagePath + location.hash);
}
updateLanguageLink();
window.addEventListener("hashchange", updateLanguageLink);

for (const button of document.querySelectorAll("[data-copy]")) {
  const label = button.querySelector("span");
  const original = label.textContent;
  let timeout;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(
        button.closest(".codebox").querySelector("code").textContent,
      );
      label.textContent = button.dataset.copied;
    } catch {
      const selection = getSelection();
      const range = document.createRange();
      range.selectNodeContents(
        button.closest(".codebox").querySelector("code"),
      );
      selection.removeAllRanges();
      selection.addRange(range);
      label.textContent = button.dataset.error;
    }
    clearTimeout(timeout);
    timeout = setTimeout(() => {
      label.textContent = original;
    }, 2200);
  });
}

const reports = [...document.querySelectorAll("[data-report]")];
if (reports.length) {
  function choose(hash) {
    const key = hash === "#mismatched" ? "mismatched" : "matched";
    for (const panel of reports) panel.hidden = panel.dataset.report !== key;
    for (const tab of document.querySelectorAll("[data-case]")) {
      tab.setAttribute("aria-current", String(tab.dataset.case === key));
    }
    updateLanguageLink();
  }
  for (const tab of document.querySelectorAll("[data-case]")) {
    tab.addEventListener("click", (event) => {
      if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey)
        return;
      event.preventDefault();
      if (location.hash !== tab.hash) history.pushState(null, "", tab.hash);
      choose(location.hash);
    });
  }
  choose(location.hash);
  window.addEventListener("popstate", () => choose(location.hash));
  window.addEventListener("hashchange", () => choose(location.hash));
}

const sculpture = document.querySelector(".sculpture");
if (sculpture) {
  const motion = document.querySelector("[data-motion-toggle]");
  const preference = matchMedia("(prefers-reduced-motion: reduce)");
  let paused = preference.matches;
  let frame = 0;
  let pointerX = 0,
    pointerY = 0;
  const syncMotion = () => {
    const stopped = paused || preference.matches;
    document.documentElement.dataset.motion = stopped ? "off" : "on";
    motion.setAttribute("aria-pressed", String(stopped));
    motion.setAttribute(
      "aria-label",
      stopped ? motion.dataset.play : motion.dataset.pause,
    );
    motion.hidden = preference.matches;
  };
  function render() {
    frame = 0;
    if (paused || preference.matches) return;
    const travel = Math.min(window.scrollY, sculpture.clientHeight) * 0.075;
    sculpture.style.setProperty("--travel", travel.toFixed(1) + "px");
    sculpture.style.setProperty("--shift-x", pointerX.toFixed(1) + "px");
    sculpture.style.setProperty("--shift-y", pointerY.toFixed(1) + "px");
  }
  function queue() {
    if (!frame && !paused && !preference.matches)
      frame = requestAnimationFrame(render);
  }
  motion.addEventListener("click", () => {
    paused = !paused;
    syncMotion();
    queue();
  });
  preference.addEventListener("change", () => {
    paused = preference.matches;
    syncMotion();
    queue();
  });
  window.addEventListener("scroll", queue, { passive: true });
  sculpture.addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse" || paused || preference.matches) return;
    const box = sculpture.getBoundingClientRect();
    pointerX = ((e.clientX - box.left) / box.width - 0.5) * 12;
    pointerY = ((e.clientY - box.top) / box.height - 0.5) * 10;
    queue();
  });
  sculpture.addEventListener("pointerleave", () => {
    pointerX = pointerY = 0;
    queue();
  });
  syncMotion();
  queue();
}
