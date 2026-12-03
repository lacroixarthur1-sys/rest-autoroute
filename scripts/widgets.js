/* RA-WIDGETS — signalement d'erreur + sondage « site utile ? ».
   Source unique : scripts/widgets.js (injecté par generate_seo_pages.py et
   par apply_theme.py). __FORMSPREE_URL__ est remplacé à l'injection. */
  function raPost(data) {
    return fetch("__FORMSPREE_URL__", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify(data)
    }).then(function (r) { return r.ok; }).catch(function () { return false; });
  }

  /* Petite fenêtre avec un champ texte, puis envoi à Formspree. */
  function raAskText(o) {
    var d = document.createElement("dialog");
    d.className = "ra-dialog";
    d.innerHTML = '<form class="ra-dialog-box">'
      + '<p class="ra-dialog-title"></p><p class="ra-dialog-sub"></p>'
      + '<textarea rows="4" maxlength="2000"></textarea>'
      + '<p class="ra-dialog-status" hidden></p>'
      + '<div class="ra-dialog-actions">'
      + '<button type="button" class="ra-btn ra-cancel">Annuler</button>'
      + '<button type="submit" class="ra-btn ra-send">Envoyer</button>'
      + '</div></form>';
    d.querySelector(".ra-dialog-title").textContent = o.title;
    var sub = d.querySelector(".ra-dialog-sub");
    if (o.sub) sub.textContent = o.sub; else sub.remove();
    var ta = d.querySelector("textarea");
    ta.placeholder = o.placeholder || "";
    ta.required = !!o.required;
    var st = d.querySelector(".ra-dialog-status");
    var send = d.querySelector(".ra-send");
    var sent = false;
    function close() { if (d.open) d.close(); }
    d.addEventListener("close", function () {
      if (!sent && o.onCancel) o.onCancel();
      d.remove();
    });
    d.querySelector(".ra-cancel").addEventListener("click", close);
    d.addEventListener("click", function (e) { if (e.target === d) close(); });
    d.querySelector("form").addEventListener("submit", function (e) {
      e.preventDefault();
      var msg = ta.value.trim();
      if (o.required && !msg) { ta.focus(); return; }
      send.disabled = true;
      send.textContent = "Envoi...";
      var data = { message: msg };
      for (var k in o.payload) data[k] = o.payload[k];
      raPost(data).then(function (ok) {
        st.hidden = false;
        if (ok) {
          sent = true;
          st.textContent = "Merci, c'est bien reçu ✓";
          if (o.onSent) o.onSent();
          setTimeout(close, 1200);
        } else {
          st.textContent = "Erreur d'envoi, réessayez.";
          send.disabled = false;
          send.textContent = "Envoyer";
        }
      });
    });
    document.body.appendChild(d);
    d.showModal();
    ta.focus();
  }

  function reportAireError(btn, ev, aireName, routeId, pageUrl) {
    if (ev) { ev.preventDefault(); ev.stopPropagation(); }
    if (btn.disabled) return;
    raAskText({
      title: "Signaler une erreur",
      sub: aireName + (routeId ? " · " + routeId : ""),
      placeholder: "Décrivez l'erreur : restaurant fermé ou manquant, mauvais sens de circulation, service absent…",
      required: true,
      payload: {
        type: "Signalement d'erreur",
        _subject: "Signalement Rest'Autoroute : " + aireName,
        aire: aireName,
        autoroute: routeId || "",
        page: pageUrl || location.href
      },
      onSent: function () {
        btn.textContent = "Signalé, merci ✓";
        btn.disabled = true;
      }
    });
  }

  function sendFeedback(btn) {
    var wrap = btn.closest(".feedback-widget");
    var val = btn.dataset.val;
    var payload = {
      type: "Sondage : site utile ?",
      _subject: "Rest'Autoroute — sondage : " + val,
      reponse: val,
      page: location.href
    };
    function finish(ok) {
      wrap.querySelector(".feedback-q").style.display = "none";
      wrap.querySelectorAll(".feedback-btn").forEach(function (b) { b.style.display = "none"; });
      var t = wrap.querySelector(".feedback-thanks");
      t.textContent = ok ? "Merci pour votre retour !" : "Erreur d'envoi, réessayez plus tard.";
      t.hidden = false;
    }
    wrap.querySelectorAll(".feedback-btn").forEach(function (b) { b.disabled = true; });
    if (val === "Non") {
      /* Le « Non » est envoyé dans tous les cas, avec ou sans explication. */
      raAskText({
        title: "Dommage ! Qu'est-ce qui n'allait pas ?",
        sub: "Facultatif, mais ça nous aide à améliorer le site.",
        placeholder: "ex : il manque une aire, un restaurant a fermé, je n'ai pas trouvé ce que je cherchais…",
        payload: payload,
        onSent: function () { finish(true); },
        onCancel: function () { raPost(payload).then(finish); }
      });
      return;
    }
    raPost(payload).then(finish);
  }
/* RA-WIDGETS:end */
