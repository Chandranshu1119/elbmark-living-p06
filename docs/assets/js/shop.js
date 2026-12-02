/* Elbmark Living demo shop. Every action pushes a GA4 e-commerce event to window.dataLayer.
   Nothing is charged. No personal data is collected or sent. */
(function () {
  "use strict";
  var EUR = new Intl.NumberFormat("de-DE", { style: "currency", currency: "EUR" });
  var dl = (window.dataLayer = window.dataLayer || []);
  var page = document.documentElement.getAttribute("data-page");

  /* Catalogue: all 180 products of the project's products table (see products.js). */
  var CATS = window.ELBMARK_CATEGORIES;
  var TINT = { 1: "#ebe3da", 2: "#e1e6ec", 3: "#e4e8e1", 4: "#dde8e6", 5: "#eadfd2", 6: "#e1e5ee" };
  var BLURB = {
    Apparel: "Everyday clothing for the colder months, from shirts and knitwear to coats.",
    Footwear: "Sneakers, boots and sandals for the city, the trail and in between.",
    Home: "Textiles, lighting, kitchenware and furniture for the home.",
    Outdoor: "Tents, packs, sleeping gear and shell layers for time outside.",
    Accessories: "Bags, wallets, watches, scarves and other things you carry or wear.",
    Fitness: "Mats, weights, machines and small gear for training at home."
  };
  var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  var PRODUCTS = window.ELBMARK_PRODUCTS.map(function (r) {
    return { num: r[0], id: "SKU-" + ("000000000" + r[0]).slice(-9), name: r[1], catId: r[2], cat: CATS[r[2]], brand: r[3], price: r[4] / 100,
      launched: MONTHS[parseInt(r[5].slice(5), 10) - 1] + " " + r[5].slice(0, 4), art: r[6], col: r[7], tint: TINT[r[2]], index: r[0] };
  });
  var BY_ID = {};
  PRODUCTS.forEach(function (p) { BY_ID[p.id] = p; });
  var IMAGES = window.ELBMARK_IMAGES || {};
  /* A real photo when assets/img/products/<SKU>.jpg is listed in images.js, otherwise a drawing. */
  function art(id) {
    var p = BY_ID[id];
    if (IMAGES[id]) { return '<img src="assets/img/products/' + IMAGES[id] + '" alt="' + p.name + '" loading="lazy" decoding="async">'; }
    return window.ElbmarkArt(p.art, p.col);
  }

  /* ---------- cart state (browser session only) ---------- */
  function load(k) { try { return JSON.parse(window.sessionStorage.getItem(k) || "null"); } catch (e) { return null; } }
  function save(k, v) { try { window.sessionStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* ignore */ } }
  /* Email offer: the CRM promotion from the project's promotions table, applied through a link. */
  var OFFER = { id: "CRM-JUL25", name: "Randomized CRM offer", rate: 0.15 };
  if (new URLSearchParams(location.search).get("promo") === OFFER.id) { save("elbmark_promo", OFFER); }
  var promo = load("elbmark_promo");
  var cart = load("elbmark_cart") || {};
  function persist() { save("elbmark_cart", cart); paintCount(); }
  function count() { return Object.keys(cart).reduce(function (n, id) { return n + cart[id]; }, 0); }
  function paintCount() {
    var n = count();
    document.querySelectorAll("[data-cart-count]").forEach(function (el) { el.textContent = n; el.hidden = n === 0; });
  }
  function totals() {
    var sub = 0;
    Object.keys(cart).forEach(function (id) { sub += BY_ID[id].price * cart[id]; });
    var disc = promo ? Math.round(sub * promo.rate * 100) / 100 : 0;
    var net = sub - disc;
    var shipping = sub === 0 ? 0 : net >= 60 ? 0 : 4.9;
    var total = Math.round((net + shipping) * 100) / 100;
    return { sub: sub, disc: disc, net: net, shipping: shipping, total: total, tax: Math.round(total * 19 / 119 * 100) / 100 };
  }

  /* ---------- dataLayer ---------- */
  function lineItem(p, qty, list) {
    var o = { item_id: p.id, item_name: p.name, item_brand: p.brand, item_category: p.cat, price: p.price, quantity: qty || 1, index: p.index };
    if (list) { o.item_list_name = list; }
    return o;
  }
  function cartItems() {
    return Object.keys(cart).map(function (id) {
      var li = lineItem(BY_ID[id], cart[id]);
      if (promo) { li.coupon = promo.id; li.discount = Math.round(BY_ID[id].price * promo.rate * 100) / 100; }
      return li;
    });
  }
  function send(name, ecommerce, extra) {
    dl.push({ ecommerce: null });
    var eco = Object.assign({ currency: "EUR" }, ecommerce);
    if (promo && eco.items && ["view_cart", "begin_checkout", "add_shipping_info", "add_payment_info", "purchase"].indexOf(name) >= 0) { eco.coupon = promo.id; }
    dl.push(Object.assign({ event: name, ecommerce: eco, customer_type: "b2c" }, extra || {}));
  }
  function addToCart(id, qty, btn) {
    var p = BY_ID[id]; qty = qty || 1;
    cart[id] = (cart[id] || 0) + qty; persist();
    send("add_to_cart", { value: p.price * qty, items: [lineItem(p, qty)] });
    if (btn) {
      var t = btn.textContent; btn.textContent = "Added"; btn.disabled = true;
      window.setTimeout(function () { btn.textContent = t; btn.disabled = false; }, 1200);
    }
  }
  function removeFromCart(id, qty) {
    var p = BY_ID[id]; qty = Math.min(qty || cart[id], cart[id]);
    cart[id] -= qty; if (cart[id] <= 0) { delete cart[id]; } persist();
    send("remove_from_cart", { value: p.price * qty, items: [lineItem(p, qty)] });
  }

  /* ---------- shared pieces ---------- */
  function card(p, list) {
    var href = "product.html?id=" + encodeURIComponent(p.id);
    return '<article class="product"><a class="tile" href="' + href + '" data-select="' + p.id + '" data-list="' + list + '" style="background:' + p.tint + '" aria-label="View ' + p.name + '">' + art(p.id) + "</a>" +
      '<div class="body"><h3><a href="' + href + '" data-select="' + p.id + '" data-list="' + list + '">' + p.name + '</a></h3><div class="meta">' + p.brand + "</div>" +
      '<div class="actions"><span class="price">' + EUR.format(p.price) + '</span><button class="btn small" type="button" data-add="' + p.id + '">Add to cart</button></div></div></article>';
  }
  function listEvent(items, list, offset) {
    send("view_item_list", { item_list_id: list.toLowerCase().replace(/\W+/g, "_"), item_list_name: list, items: items.map(function (p, i) { var li = lineItem(p, 1, list); li.index = (offset || 0) + i + 1; return li; }) });
  }
  function summaryLines(withControls) {
    return Object.keys(cart).map(function (id) {
      var p = BY_ID[id];
      var ctl = withControls
        ? '<div class="qty" role="group" aria-label="Quantity for ' + p.name + '"><button type="button" data-dec="' + id + '" aria-label="One less">&minus;</button><span>' + cart[id] + '</span><button type="button" data-inc="' + id + '" aria-label="One more">+</button></div>'
        : '<span class="muted">Qty ' + cart[id] + "</span>";
      return '<li class="cline"><a class="thumb" href="product.html?id=' + id + '" style="background:' + p.tint + '" tabindex="-1" aria-hidden="true">' + art(id) + "</a>" +
        '<div class="info"><a href="product.html?id=' + id + '"><strong>' + p.name + '</strong></a><div class="muted">' + p.brand + "</div>" + ctl +
        (withControls ? '<button class="linklike small-link" type="button" data-remove="' + id + '">Remove</button>' : "") + "</div>" +
        '<span class="price">' + EUR.format(p.price * cart[id]) + "</span></li>";
    }).join("");
  }
  function totalsBlock() {
    var t = totals();
    return '<div class="totals"><div><span>Subtotal</span><span>' + EUR.format(t.sub) + "</span></div>" +
      (t.disc > 0 ? '<div class="disc"><span>Email offer, 15% off</span><span>&minus;' + EUR.format(t.disc) + "</span></div>" : "") +
      "<div><span>Shipping</span><span>" + (t.shipping === 0 ? "Free" : EUR.format(t.shipping)) + "</span></div>" +
      '<div class="grand"><span>Total</span><span>' + EUR.format(t.total) + '</span></div><div class="vat muted"><span>Includes 19% VAT</span><span>' + EUR.format(t.tax) + "</span></div></div>" +
      (t.shipping > 0 ? '<p class="muted ship-hint">Add ' + EUR.format(60 - t.net) + " more for free shipping.</p>" : "");
  }
  var $ = function (s) { return document.querySelector(s); };

  /* ---------- pages ---------- */
  var views = {
    home: function () {
      var ids = [158, 168, 127, 94, 33, 9, 86, 125].map(function (n) { return "SKU-" + ("000000000" + n).slice(-9); });
      var items = ids.map(function (i) { return BY_ID[i]; });
      $("#featured").innerHTML = items.map(function (p) { return card(p, "Featured"); }).join("");
      listEvent(items, "Featured");
      $("#cats").innerHTML = Object.keys(CATS).map(function (k) {
        var n = PRODUCTS.filter(function (p) { return p.catId === +k; }).length;
        return '<a class="cat c' + k + '" href="shop.html?cat=' + CATS[k] + '"><h3>' + CATS[k] + "</h3><p>" + BLURB[CATS[k]] + '</p><span class="go">' + n + " products</span></a>";
      }).join("");
      var tiles = document.querySelectorAll(".hero-art i");
      ["SKU-000000158", "SKU-000000168", "SKU-000000033", "SKU-000000094"].forEach(function (id, n) { if (tiles[n]) { tiles[n].innerHTML = window.ElbmarkArt(BY_ID[id].art, BY_ID[id].col); } });
    },
    shop: function () {
      var grid = $("#grid"), sort = $("#sort"), more = $("#more"), qEl = $("#q"), chipBox = $("#chips");
      var params = new URLSearchParams(location.search);
      var cat = CATS && Object.keys(CATS).some(function (k) { return CATS[k] === params.get("cat"); }) ? params.get("cat") : "All";
      var query = (params.get("q") || "").trim(), shown = 24, items = [];
      qEl.value = query;
      chipBox.innerHTML = ["All"].concat(Object.keys(CATS).map(function (k) { return CATS[k]; })).map(function (c) {
        return '<button type="button" data-cat="' + c + '" aria-pressed="false">' + c + "</button>";
      }).join("");
      function listName() { return query ? "Search results" : cat === "All" ? "All products" : cat; }
      function filter() {
        var q = query.toLowerCase();
        items = PRODUCTS.filter(function (p) {
          return (cat === "All" || p.cat === cat) && (!q || (p.name + " " + p.brand + " " + p.cat).toLowerCase().indexOf(q) >= 0);
        });
        var s = sort.value;
        if (s === "low") { items.sort(function (a, b) { return a.price - b.price; }); }
        if (s === "high") { items.sort(function (a, b) { return b.price - a.price; }); }
        if (s === "name") { items.sort(function (a, b) { return a.name.localeCompare(b.name); }); }
      }
      function paint() {
        var part = items.slice(0, shown), list = listName();
        grid.innerHTML = part.length ? part.map(function (p) { return card(p, list); }).join("") : '<div class="empty"><h2>No products found</h2><p class="muted">Try another word or choose a different category.</p></div>';
        $("#shop-title").textContent = query ? 'Results for "' + query + '"' : cat === "All" ? "All products" : cat;
        $("#count").textContent = "Showing " + part.length + " of " + items.length + (items.length === 1 ? " product" : " products");
        more.hidden = shown >= items.length;
        document.querySelectorAll("[data-cat]").forEach(function (c) { c.setAttribute("aria-pressed", c.getAttribute("data-cat") === cat ? "true" : "false"); });
        return part;
      }
      function reset(sendList) {
        shown = 24; filter(); var part = paint();
        if (sendList && part.length) { listEvent(part, listName()); }
      }
      chipBox.addEventListener("click", function (e) {
        var b = e.target.closest("[data-cat]"); if (!b) { return; }
        cat = b.getAttribute("data-cat"); reset(true);
      });
      sort.addEventListener("change", function () { reset(false); });
      $("#search-form").addEventListener("submit", function (e) {
        e.preventDefault(); query = qEl.value.trim();
        if (query) { dl.push({ event: "search", search_term: query, customer_type: "b2c" }); }
        reset(true);
      });
      more.addEventListener("click", function () {
        var from = shown; shown += 24; filter(); paint();
        var part = items.slice(from, shown);
        listEvent(part, listName(), from);
      });
      reset(true);
    },
    product: function () {
      var id = new URLSearchParams(location.search).get("id"), p = BY_ID[id], root = $("#pd");
      if (!p) { root.innerHTML = '<div class="empty"><h1>We could not find that product</h1><p><a class="btn" href="shop.html">Back to all products</a></p></div>'; $("#related-sec").hidden = true; return; }
      document.title = p.name + " | Elbmark Living";
      var qty = 1;
      root.innerHTML =
        '<div class="pd-art" style="background:' + p.tint + '">' + art(p.id) + "</div>" +
        '<div class="pd-info"><nav class="crumbs" aria-label="Breadcrumb"><a href="shop.html">Shop</a> / <a href="shop.html?cat=' + p.cat + '">' + p.cat + "</a></nav>" +
        '<p class="brand muted">' + p.brand + "</p><h1>" + p.name + '</h1><p class="price big">' + EUR.format(p.price) + '</p><p class="muted">Includes 19% VAT. Free shipping from ' + EUR.format(60) + ".</p>" +
        '<p class="lead">' + BLURB[p.cat] + "</p>" +
        '<div class="buy"><div class="qty big" role="group" aria-label="Quantity"><button type="button" id="q-dec" aria-label="One less">&minus;</button><span id="q-val">1</span><button type="button" id="q-inc" aria-label="One more">+</button></div>' +
        '<button class="btn accent" type="button" id="pd-add">Add to cart</button></div>' +
        '<p class="notice" id="pd-note" role="status" hidden>Added to your cart. <a href="cart.html">View cart</a></p>' +
        '<dl class="specs"><div><dt>Brand</dt><dd>' + p.brand + "</dd></div><div><dt>Category</dt><dd>" + p.cat + "</dd></div><div><dt>Item number</dt><dd>" + p.id + "</dd></div><div><dt>In the range since</dt><dd>" + p.launched + "</dd></div></dl>" +
        '<p class="muted small">Demo item: nothing ships.</p></div>';
      $("#q-dec").addEventListener("click", function () { qty = Math.max(1, qty - 1); $("#q-val").textContent = qty; });
      $("#q-inc").addEventListener("click", function () { qty = Math.min(20, qty + 1); $("#q-val").textContent = qty; });
      $("#pd-add").addEventListener("click", function () { addToCart(p.id, qty); $("#pd-note").hidden = false; });
      send("view_item", { value: p.price, items: [lineItem(p, 1)] });
      var same = PRODUCTS.filter(function (x) { return x.catId === p.catId && x.id !== p.id; });
      var at = same.findIndex(function (x) { return x.num > p.num; }); if (at < 0) { at = 0; }
      var rel = same.slice(at).concat(same.slice(0, at)).slice(0, 4);
      $("#related").innerHTML = rel.map(function (x) { return card(x, "Related products"); }).join("");
      listEvent(rel, "Related products");
    },
    cart: function () { renderCart(true); },
    checkout: function () {
      if (count() === 0) { location.replace("cart.html"); return; }
      $("#co-lines").innerHTML = summaryLines(false);
      $("#co-totals").innerHTML = totalsBlock();
      var place = $("#place"), payPanel = $("#pay-panel"), err = $("#pay-error"), shipped = false;
      send("begin_checkout", { value: totals().total, items: cartItems() });
      $("#to-pay").addEventListener("click", function () {
        payPanel.hidden = false; this.hidden = true;
        $("#ship-note").textContent = "Standard delivery, " + (totals().shipping === 0 ? "free" : EUR.format(totals().shipping)) + ".";
        if (!shipped) { shipped = true; send("add_shipping_info", { value: totals().total, shipping_tier: "Standard", items: cartItems() }); }
        payPanel.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      document.querySelectorAll('input[name="pay"]').forEach(function (r) {
        r.addEventListener("change", function () {
          place.disabled = false; err.hidden = true;
          send("add_payment_info", { value: totals().total, payment_type: r.value === "card_declined" ? "credit_card" : r.value, items: cartItems() });
        });
      });
      $("#co-form").addEventListener("submit", function (e) {
        e.preventDefault();
        var pay = document.querySelector('input[name="pay"]:checked');
        if (!pay) { return; }
        var t = totals();
        if (pay.value === "card_declined") {
          send("payment_failed", { value: t.total, items: cartItems() }, { payment_type: "credit_card", error_reason: "card_declined" });
          err.hidden = false;
          err.textContent = "The card was declined (simulated). Choose another payment method or try again.";
          pay.checked = false; place.disabled = true;
          return;
        }
        var id = "T-" + Date.now().toString(36).toUpperCase() + Math.floor(Math.random() * 1296).toString(36).toUpperCase();
        save("elbmark_order", { id: id, total: t.total, tax: t.tax, shipping: t.shipping, sub: t.sub, disc: t.disc, pay: pay.value, items: cartItems(), lines: Object.keys(cart).map(function (k) { return [k, cart[k]]; }), sent: false });
        cart = {}; persist();
        location.href = "confirmation.html";
      });
    },
    confirmation: function () {
      var o = load("elbmark_order"), root = $("#done");
      if (!o) { root.innerHTML = '<h1>No recent order</h1><p>Place a demo order from your cart to see this page.</p><p><a class="btn" href="shop.html">Go to the shop</a></p>'; return; }
      var payName = { credit_card: "Card", invoice: "Invoice", paypal: "PayPal" }[o.pay] || o.pay;
      root.innerHTML = '<p class="tick" aria-hidden="true">&#10003;</p><h1>Thank you for your demo order</h1><p class="lead">Order <strong>' + o.id + "</strong>, paid by " + payName + ". Nothing was charged and nothing will ship.</p>" +
        '<ul class="clist">' + o.lines.map(function (l) { var p = BY_ID[l[0]]; return '<li class="cline"><span class="thumb" style="background:' + p.tint + '">' + art(p.id) + '</span><div class="info"><strong>' + p.name + '</strong><div class="muted">Qty ' + l[1] + '</div></div><span class="price">' + EUR.format(p.price * l[1]) + "</span></li>"; }).join("") + "</ul>" +
        '<div class="totals"><div><span>Subtotal</span><span>' + EUR.format(o.sub) + "</span></div>" + (o.disc > 0 ? '<div class="disc"><span>Email offer, 15% off</span><span>&minus;' + EUR.format(o.disc) + "</span></div>" : "") + "<div><span>Shipping</span><span>" + (o.shipping === 0 ? "Free" : EUR.format(o.shipping)) + '</span></div><div class="grand"><span>Total</span><span>' + EUR.format(o.total) + '</span></div><div class="vat muted"><span>Includes 19% VAT</span><span>' + EUR.format(o.tax) + "</span></div></div>" +
        '<p><a class="btn" href="shop.html">Continue shopping</a></p>';
      if (!o.sent) {
        o.sent = true; save("elbmark_order", o);
        send("purchase", { transaction_id: o.id, value: o.total, tax: o.tax, shipping: o.shipping, items: o.items }, { payment_type: o.pay });
        try { window.sessionStorage.removeItem("elbmark_promo"); } catch (e) { /* ignore */ }
      }
    },
    business: function () {
      var sel = $("#q-product");
      sel.innerHTML = Object.keys(CATS).map(function (k) {
        return '<optgroup label="' + CATS[k] + '">' + PRODUCTS.filter(function (p) { return p.catId === +k; }).map(function (p) { return '<option value="' + p.id + '">' + p.name + " (" + EUR.format(p.price) + ")</option>"; }).join("") + "</optgroup>";
      }).join("");
      $("#quote-form").addEventListener("submit", function (e) {
        e.preventDefault();
        var p = BY_ID[sel.value], qty = Math.max(10, parseInt($("#q-qty").value, 10) || 10), value = Math.round(p.price * qty * 100) / 100;
        dl.push({ ecommerce: null });
        var quoteId = "Q-" + Date.now().toString(36).toUpperCase() + Math.floor(Math.random() * 1296).toString(36).toUpperCase();
        dl.push({ event: "generate_lead", lead_source: "quote_form", quote_id: quoteId, customer_type: "b2b", ecommerce: { currency: "EUR", value: value, items: [lineItem(p, qty)] } });
        $("#q-result").hidden = false;
        $("#q-result").textContent = "Thank you. Quote request " + quoteId + " for " + qty + " x " + p.name + " (list value " + EUR.format(value) + ") is recorded. This is a demo, so no message was sent.";
      });
    }
  };

  function promoBanner(slot, where) {
    var el = $("#promo-slot");
    if (!el || !promo) { return; }
    el.hidden = false;
    el.innerHTML = '<div class="promo-card"><div><strong>Your email offer: ' + Math.round(promo.rate * 100) + '% off your order</strong><span class="muted"> Applied automatically in your cart.</span></div><a class="btn small" href="shop.html" data-promo>Shop with the offer</a></div>';
    dl.push({ ecommerce: null });
    dl.push({ event: "view_promotion", ecommerce: { creative_name: "Email offer banner", creative_slot: where, promotion_id: promo.id, promotion_name: promo.name }, customer_type: "b2c" });
  }
  function renderCart(first) {
    var root = $("#cart-root");
    if (count() === 0) {
      root.innerHTML = '<div class="empty"><h2>Your cart is empty</h2><p>Add something from the shop to try the checkout.</p><p><a class="btn" href="shop.html">Browse products</a></p></div>';
      return;
    }
    root.innerHTML = '<div class="cart-grid"><ul class="clist">' + summaryLines(true) + '</ul><aside class="panel"><h2>Order summary</h2>' + totalsBlock() + '<a class="btn accent block" href="checkout.html">Go to checkout</a></aside></div>';
    if (first) { send("view_cart", { value: Math.round(totals().net * 100) / 100, items: cartItems() }); }
  }

  document.addEventListener("click", function (e) {
    var t = e.target.closest("[data-select],[data-add],[data-inc],[data-dec],[data-remove],[data-promo]");
    if (!t) { return; }
    if (t.hasAttribute("data-promo") && promo) {
      dl.push({ ecommerce: null });
      dl.push({ event: "select_promotion", ecommerce: { creative_name: "Email offer banner", creative_slot: page, promotion_id: promo.id, promotion_name: promo.name }, customer_type: "b2c" });
    } else if (t.hasAttribute("data-select")) {
      var p = BY_ID[t.getAttribute("data-select")], list = t.getAttribute("data-list");
      send("select_item", { item_list_name: list, items: [lineItem(p, 1, list)] });
    } else if (t.hasAttribute("data-add")) { addToCart(t.getAttribute("data-add"), 1, t); }
    else if (t.hasAttribute("data-inc")) { addToCart(t.getAttribute("data-inc"), 1); renderCart(false); }
    else if (t.hasAttribute("data-dec")) { removeFromCart(t.getAttribute("data-dec"), 1); renderCart(false); }
    else if (t.hasAttribute("data-remove")) { removeFromCart(t.getAttribute("data-remove")); renderCart(false); }
  });

  paintCount();
  if (page === "home") { promoBanner("home_top", "home_top"); }
  if (views[page]) { views[page](); }
})();
