/* Shared behaviour: consent banner, footer links, repo/dashboard links. */
(function () {
  "use strict";
  var banner = document.createElement("section");
  banner.className = "consent";
  banner.setAttribute("role", "dialog");
  banner.setAttribute("aria-label", "Analytics consent");
  banner.hidden = true;
  banner.innerHTML =
    '<p>This site measures how the demo shop is used with Google Analytics, but only if you allow it. ' +
    'The shop works the same either way. <a href="privacy.html">Privacy and imprint</a></p>' +
    '<div class="row"><button class="btn" type="button" data-choice="granted">Allow analytics</button>' +
    '<button class="btn ghost" type="button" data-choice="denied">Decline</button></div>';
  document.body.appendChild(banner);

  function show() { banner.hidden = false; }
  function hide() { banner.hidden = true; }

  banner.addEventListener("click", function (e) {
    var choice = e.target && e.target.getAttribute("data-choice");
    if (choice) { window.elbmarkConsent.set(choice); hide(); }
  });
  document.querySelectorAll("[data-open-consent]").forEach(function (b) { b.addEventListener("click", show); });
  if (window.elbmarkConsent && window.elbmarkConsent.state() === "unset") { show(); }

  var cfg = window.SITE || {};
  document.querySelectorAll("[data-repo]").forEach(function (a) { a.href = cfg.repoUrl || "#"; });
  document.querySelectorAll("[data-dashboard]").forEach(function (a) {
    if (cfg.dashboardUrl) { a.href = cfg.dashboardUrl; } else { a.hidden = true; }
  });
  [["email", function (v) { return "mailto:" + v; }], ["linkedin", function (v) { return v; }], ["github", function (v) { return v; }]].forEach(function (c) {
    var v = cfg[c[0] === "email" ? "email" : c[0] + "Url"];
    document.querySelectorAll('[data-contact="' + c[0] + '"]').forEach(function (a) { if (v) { a.href = c[1](v); if (c[0] === "email") { a.textContent = v; } } else { a.hidden = true; } });
  });
  var y = document.getElementById("year"); if (y) { y.textContent = new Date().getFullYear(); }
  var tm = document.querySelector(".treemap");
  if (tm) {
    var out = document.getElementById("readout");
    var base = out ? out.innerHTML : "";
    function on(t) { tm.classList.add("hovering"); t.classList.add("on"); if (out) { out.innerHTML = "<b>" + t.getAttribute("data-t") + "</b>, " + t.getAttribute("data-r") + " rows. " + t.getAttribute("data-d") + "."; } }
    function off(t) { tm.classList.remove("hovering"); t.classList.remove("on"); if (out) { out.innerHTML = base; } }
    tm.querySelectorAll(".tile").forEach(function (t) {
      t.addEventListener("mouseenter", function () { on(t); });
      t.addEventListener("mouseleave", function () { off(t); });
      t.addEventListener("focus", function () { on(t); });
      t.addEventListener("blur", function () { off(t); });
    });
  }
})();
