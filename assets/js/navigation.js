/* NestNook mobile navigation — progressive enhancement only.
   The navigation works without JavaScript (full menu visible).
   When this script runs it collapses the menu on small screens
   and wires the toggle button. No libraries. */
(function () {
  "use strict";
  var doc = document.documentElement;
  doc.classList.add("js");

  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("main-nav");
  if (!toggle || !nav) return;

  function setOpen(open) {
    nav.setAttribute("data-open", open ? "true" : "false");
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
    toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    toggle.querySelector(".nav-toggle-label").textContent = open ? "Close" : "Menu";
  }

  toggle.addEventListener("click", function () {
    setOpen(nav.getAttribute("data-open") !== "true");
  });

  // Keep the menu usable when the viewport grows past the mobile breakpoint.
  var mq = window.matchMedia("(min-width: 768px)");
  function onViewportChange(e) {
    if (e.matches) setOpen(false);
  }
  if (mq.addEventListener) mq.addEventListener("change", onViewportChange);
})();
