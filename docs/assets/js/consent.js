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
