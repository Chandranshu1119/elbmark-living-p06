/* Loaded in <head> before anything else.
   1. Sets Google Consent Mode v2 defaults to "denied".
   2. Restores a saved choice.
   3. Loads Google Tag Manager only when a real container ID is configured. */
(function () {
  "use strict";
  var KEY = "elbmark_consent_v1";
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  window.gtag = gtag;

  /* Test mode: run localStorage.setItem("elbmark_debug","1") in the browser console.
     Turns on GA4 DebugView and records outgoing GA4 requests in sessionStorage ("__cap"). Off for normal visitors. */
  var debug = false;
  try { debug = window.localStorage.getItem("elbmark_debug") === "1"; } catch (e) { /* ignore */ }
  if (debug) {
    var rec = function (kind, url, body) {
      try {
        var a = JSON.parse(window.sessionStorage.getItem("__cap") || "[]");
        a.push({ k: kind, u: String(url).slice(0, 1500), b: body == null ? "" : String(body).slice(0, 3000) });
        window.sessionStorage.setItem("__cap", JSON.stringify(a));
      } catch (e) { /* ignore */ }
    };
    var sb = navigator.sendBeacon;
    navigator.sendBeacon = function (u, d) { if (/collect/.test(u)) { rec("beacon", u, d); } return sb.apply(this, arguments); };
    var ft = window.fetch;
    window.fetch = function (u, o) { var s = typeof u === "string" ? u : (u && u.url); if (/g\/collect/.test(s)) { rec("fetch", s, o && o.body); } return ft.apply(this, arguments); };
    var xo = XMLHttpRequest.prototype.open, xs = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.open = function (m, u) { this.__u = u; return xo.apply(this, arguments); };
    XMLHttpRequest.prototype.send = function (b) { if (/g\/collect/.test(this.__u || "")) { rec("xhr", this.__u, b); } return xs.apply(this, arguments); };
    var d = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, "src");
    Object.defineProperty(HTMLImageElement.prototype, "src", { set: function (v) { if (/g\/collect/.test(v)) { rec("img", v, ""); } d.set.call(this, v); }, get: d.get });
    gtag("set", "debug_mode", true);
  }

  var saved = null;
  try { saved = window.localStorage.getItem(KEY); } catch (e) { /* storage blocked */ }

  gtag("consent", "default", {
    ad_storage: "denied",
    ad_user_data: "denied",
    ad_personalization: "denied",
    analytics_storage: saved === "granted" ? "granted" : "denied",
    wait_for_update: 500
  });
  gtag("set", "ads_data_redaction", true);

  window.dataLayer.push({ page_type: document.documentElement.getAttribute("data-page") || "page" });

  window.elbmarkConsent = {
    state: function () { return saved || "unset"; },
    set: function (value) {
      saved = value === "granted" ? "granted" : "denied";
      try { window.localStorage.setItem(KEY, saved); } catch (e) { /* ignore */ }
      gtag("consent", "update", { analytics_storage: saved });
      document.dispatchEvent(new CustomEvent("consentchange", { detail: saved }));
    }
  };

  var id = (window.SITE || {}).gtmId;
  window.elbmarkGtmLoaded = false;
  if (id && /^GTM-[A-Z0-9]+$/.test(id) && id !== "GTM-XXXXXXX") {
    window.dataLayer.push({ "gtm.start": new Date().getTime(), event: "gtm.js" });
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtm.js?id=" + encodeURIComponent(id);
    document.head.appendChild(s);
    window.elbmarkGtmLoaded = true;
  }
})();
