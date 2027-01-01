/* Small, dependency-free helpers: loading overlay, double-submit guard, confirm dialog, copy buttons, animated bars. */
(function () {
  "use strict";

  document.querySelectorAll(".password-toggle").forEach(function (button) {
    button.addEventListener("click", function () {
      var input = document.getElementById(button.getAttribute("aria-controls"));
      if (!input) { return; }
      var showing = input.type === "password";
      input.type = showing ? "text" : "password";
      button.textContent = showing ? "Hide" : "Show";
      button.setAttribute("aria-label", showing ? "Hide password" : "Show password");
      button.setAttribute("aria-pressed", String(showing));
    });
  });

  // Animate progress bars (width comes from data-value so the CSS transition runs)
  window.addEventListener("load", function () {
    document.querySelectorAll(".bar > span[data-value]").forEach(function (el) {
      requestAnimationFrame(function () { el.style.width = el.dataset.value + "%"; });
    });
    document.querySelectorAll(".ring .fill[data-offset]").forEach(function (el) {
      requestAnimationFrame(function () { el.style.strokeDashoffset = el.dataset.offset; });
    });
  });

  var overlay = document.getElementById("loadingOverlay");
  var overlayText = document.getElementById("loadingText");
  var confirmModalEl = document.getElementById("confirmModal");
  var confirmModal = confirmModalEl && window.bootstrap ? new bootstrap.Modal(confirmModalEl) : null;
  var pendingForm = null;
  var submittedForms = new WeakSet();

  function startSubmit(form) {
    if (submittedForms.has(form)) { return; }
    submittedForms.add(form);
    var msg = form.getAttribute("data-loading");
    if (msg && overlay) {
      overlayText.textContent = msg;
      overlay.classList.add("show");
    }
    // Disable submit buttons AFTER the browser has collected the form data (prevents duplicate submissions)
    setTimeout(function () {
      form.querySelectorAll("button[type=submit], input[type=submit]").forEach(function (b) {
        b.disabled = true;
        b.dataset.submitBusy = "1";
        if (b.dataset.busyText) { b.dataset.originalText = b.textContent; b.textContent = b.dataset.busyText; }
      });
    }, 0);
  }

  document.addEventListener("submit", function (e) {
    var form = e.target;
    if (!(form instanceof HTMLFormElement)) { return; }
    if (e.submitter && e.submitter.hasAttribute("data-no-lock")) { return; }
    if (submittedForms.has(form)) { e.preventDefault(); return; }
    if (form.dataset.confirmed === "1") { startSubmit(form); return; }
    var text = form.getAttribute("data-confirm");
    if (text) {
      e.preventDefault();
      if (confirmModal) {
        pendingForm = form;
        document.getElementById("confirmText").textContent = text;
        confirmModal.show();
      } else if (window.confirm(text)) {
        form.dataset.confirmed = "1";
        form.submit();
      }
      return;
    }
    startSubmit(form);
  });

  var okBtn = document.getElementById("confirmOk");
  if (okBtn) {
    okBtn.addEventListener("click", function () {
      if (pendingForm) {
        pendingForm.dataset.confirmed = "1";
        confirmModal.hide();
        pendingForm.requestSubmit ? pendingForm.requestSubmit() : pendingForm.submit();
      }
    });
  }

  // Back/forward cache: make sure the overlay never stays visible
  window.addEventListener("pageshow", function () {
    if (overlay) { overlay.classList.remove("show"); }
    submittedForms = new WeakSet();
    document.querySelectorAll("[data-submit-busy='1']").forEach(function (button) {
      button.disabled = false;
      if (button.dataset.originalText) { button.textContent = button.dataset.originalText; delete button.dataset.originalText; }
      delete button.dataset.submitBusy;
    });
  });

  // Copy-to-clipboard buttons: <button class="copy-btn" data-copy="text">
  document.addEventListener("click", function (e) {
    var btn = e.target.closest(".copy-btn");
    if (!btn) { return; }
    var text = btn.getAttribute("data-copy") || "";
    var old = btn.textContent;
    var done = function () { btn.textContent = "Copied!"; btn.setAttribute("aria-label", "Copied to clipboard"); setTimeout(function () { btn.textContent = old; btn.removeAttribute("aria-label"); }, 1400); };
    var failed = function () { btn.textContent = "Copy unavailable"; setTimeout(function () { btn.textContent = old; }, 1800); };
    if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(text).then(done).catch(failed); }
    else {
      var ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select();
      try { if (document.execCommand("copy")) { done(); } else { failed(); } } catch (err) { failed(); }
      document.body.removeChild(ta);
    }
  });

  // Upload zone: show chosen filename + drag & drop
  var zone = document.querySelector(".upload-zone");
  if (zone) {
    var input = zone.querySelector("input[type=file]");
    var label = zone.querySelector(".file-name");
    var clear = document.querySelector("[data-clear-upload]");
    var update = function () {
      if (!input.files.length) { label.textContent = ""; if (clear) clear.hidden = true; return; }
      var file = input.files[0], size = file.size;
      label.textContent = file.name + " (" + Math.round(size / 1024) + " KB)";
      if (clear) clear.hidden = false;
    };
    input.addEventListener("change", update);
    if (clear) clear.addEventListener("click", function () { input.value = ""; update(); });
    ["dragenter", "dragover"].forEach(function (ev) { zone.addEventListener(ev, function (e) { e.preventDefault(); zone.classList.add("drag"); }); });
    ["dragleave", "drop"].forEach(function (ev) { zone.addEventListener(ev, function (e) { e.preventDefault(); zone.classList.remove("drag"); }); });
    zone.addEventListener("drop", function (e) { if (e.dataTransfer.files.length) { input.files = e.dataTransfer.files; update(); } });
  }

  // Quick-fill chips: <button type="button" data-fill="#topics" data-value="SQL"> appends a topic to a text box
  document.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-fill]");
    if (!btn) { return; }
    var input = document.querySelector(btn.getAttribute("data-fill"));
    if (!input) { return; }
    var items = input.value.split(",").map(function (t) { return t.trim(); }).filter(Boolean);
    var v = btn.getAttribute("data-value");
    if (items.map(function (t) { return t.toLowerCase(); }).indexOf(v.toLowerCase()) === -1) { items.push(v); }
    input.value = items.join(", ");
    input.focus();
  });

  // Multiple-choice questions: <form data-choice-form> keeps its [data-submit-choice] button disabled until an option is
  // selected. The server re-checks the choice, so this only prevents obvious empty submissions.
  document.querySelectorAll("form[data-choice-form]").forEach(function (form) {
    var btn = form.querySelector("[data-submit-choice]");
    if (!btn) { return; }
    var update = function () { btn.disabled = !form.querySelector("input[name=choice]:checked"); };
    form.addEventListener("change", update);
    window.addEventListener("pageshow", update);
    update();
  });

  // Written answers: <form data-written-form> keeps Submit disabled until the box has text, and the microphone button
  // fills the box with speech-to-text from the browser's Web Speech API (Chrome / Edge). Nothing is recorded or stored;
  // the server only receives the final text. Unsupported browsers keep typing and see a short message.
  document.querySelectorAll("form[data-written-form]").forEach(function (form) {
    var box = form.querySelector("[data-answer-box]");
    var submit = form.querySelector("[data-submit-answer]");
    var mic = form.querySelector("[data-mic-btn]");
    var label = form.querySelector("[data-mic-label]");
    var status = form.querySelector("[data-mic-status]");
    var method = form.querySelector("[data-input-method]");
    var metricBox = form.querySelector("[data-voice-metrics]");
    var sync = function () { if (submit) { submit.disabled = !box.value.trim(); } };
    box.addEventListener("input", sync);
    window.addEventListener("pageshow", sync);
    sync();
    if (!mic) { return; }

    var readBtn = document.querySelector("[data-read-question]");
    var readStatus = document.querySelector("[data-read-status]");
    if (readBtn) {
      if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) { readBtn.disabled = true; readStatus.textContent = "Question read-aloud is not supported in this browser."; }
      else { readBtn.addEventListener("click", function () {
        window.speechSynthesis.cancel();
        var utterance = new SpeechSynthesisUtterance(document.getElementById("qtext").textContent);
        utterance.onstart = function () { readStatus.textContent = "Reading question aloud."; };
        utterance.onend = function () { readStatus.textContent = "Read-aloud finished."; };
        utterance.onerror = function () { readStatus.textContent = "Read-aloud could not start. You can read the question above."; };
        window.speechSynthesis.speak(utterance);
      }); }
    }

    var say = function (msg, isErr) { status.textContent = msg || ""; status.classList.toggle("err", !!isErr); };
    var Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Rec) {
      mic.disabled = true;
      say("Voice input is not supported in this browser. Please type your answer, or open this page in Chrome or Edge.", true);
      if (metricBox) { metricBox.textContent = "Speech metrics are unavailable in this browser. Typed answers remain fully supported."; }
      return;
    }
    var rec = null, listening = false, base = "", finalText = "", startedAt = 0, timerId = null, voiceSeconds = 0;
    var setUi = function (on) {
      listening = on;
      mic.classList.toggle("listening", on);
      mic.setAttribute("aria-pressed", on ? "true" : "false");
      label.textContent = on ? "Stop listening" : "Speak your answer";
    };
    var push = function (interim) {
      var text = (base + finalText + (interim || "")).replace(/\s+/g, " ").trimStart();
      box.value = text.slice(0, box.maxLength > 0 ? box.maxLength : 3000);
      box.dispatchEvent(new Event("input", { bubbles: true }));
    };
    var errors = {
      "not-allowed": "Microphone access is blocked. Allow the microphone for this site in your browser settings, then try again.",
      "service-not-allowed": "Microphone access is blocked. Allow the microphone for this site in your browser settings, then try again.",
      "no-speech": "I did not hear anything. Check your microphone and press the button again.",
      "audio-capture": "No microphone was found. Connect one, or type your answer.",
      "network": "Speech recognition needs an internet connection in this browser. Please type your answer."
    };
    var stop = function () { if (rec && listening) { try { rec.stop(); } catch (e) { /* already stopped */ } } };
    var updateVoiceMetrics = function () {
      if (!metricBox) { return; }
      var transcript = finalText.trim();
      var words = transcript ? transcript.match(/[\p{L}\p{N}']+/gu) || [] : [];
      var fillers = (transcript.match(/\b(?:um+|uh+|erm|hmm+)\b/gi) || []).length;
      var repeated = 0;
      for (var i = 1; i < words.length; i++) { if (words[i].toLowerCase() === words[i - 1].toLowerCase()) { repeated++; } }
      var wpm = voiceSeconds > 0 ? Math.round(words.length * 60 / voiceSeconds) : 0;
      metricBox.textContent = transcript ? "Recognition duration " + voiceSeconds + " sec · " + words.length + " recognized words · estimated " + wpm + " words/min · " + fillers + " possible filler words · " + repeated + " repeated adjacent words. These are rough local coaching counts; speech recognition errors and pauses are not assessed." : "No speech transcript was available to calculate speaking metrics. You can type your answer instead.";
    };

    mic.addEventListener("click", function () {
      if (listening) { stop(); return; }
      rec = new Rec();
      rec.lang = mic.getAttribute("data-lang") || navigator.language || "en-US";
      rec.continuous = true;
      rec.interimResults = true;
      base = box.value ? box.value.replace(/\s+$/, "") + " " : "";
      finalText = "";
      rec.onstart = function () {
        setUi(true); startedAt = Date.now(); voiceSeconds = 0; finalText = "";
        if (metricBox) { metricBox.textContent = "Voice input is active. Press Stop listening when you finish."; }
        timerId = window.setInterval(function () { voiceSeconds = Math.max(1, Math.round((Date.now() - startedAt) / 1000)); }, 500);
        say("Listening… speak your answer. Press the button again to stop.");
      };
      rec.onresult = function (ev) {
        var interim = "";
        for (var i = ev.resultIndex; i < ev.results.length; i++) {
          var t = ev.results[i][0].transcript;
          if (ev.results[i].isFinal) { finalText += t + " "; } else { interim += t; }
        }
        if (method) { method.value = "voice"; }
        push(interim);
      };
      rec.onerror = function (ev) { say(errors[ev.error] || "Voice input stopped (" + ev.error + "). You can keep typing.", ev.error !== "aborted"); };
      rec.onend = function () {
        setUi(false);
        if (timerId) { window.clearInterval(timerId); timerId = null; }
        if (startedAt) { voiceSeconds = Math.max(1, Math.round((Date.now() - startedAt) / 1000)); }
        updateVoiceMetrics();
        if (!status.classList.contains("err")) { say(box.value.trim() ? "Stopped. Review or edit the text, then press Submit answer." : ""); }
      };
      status.classList.remove("err");
      try { rec.start(); } catch (e) { say("Could not start the microphone. Please try again.", true); setUi(false); }
    });
    form.addEventListener("submit", stop);
    window.addEventListener("pagehide", stop);
    window.addEventListener("pagehide", function () { if (timerId) { window.clearInterval(timerId); } if (window.speechSynthesis) { window.speechSynthesis.cancel(); } });
  });

  // Live word counter for answer boxes: <textarea data-counter="#id">
  document.querySelectorAll("textarea[data-counter]").forEach(function (ta) {
    var out = document.querySelector(ta.getAttribute("data-counter"));
    var upd = function () { var n = ta.value.trim() ? ta.value.trim().split(/\s+/).length : 0; out.textContent = n + " words"; };
    ta.addEventListener("input", upd); upd();
  });

  // Saved appearance preference, system theme is selected by the early head script.
  var themeButton = document.getElementById("themeToggle");
  if (themeButton) {
    var setThemeLabel = function () {
      var dark = document.documentElement.dataset.theme === "dark";
      themeButton.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
      themeButton.textContent = dark ? "☼" : "◐";
    };
    setThemeLabel();
    themeButton.addEventListener("click", function () {
      var theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = theme;
      try { localStorage.setItem("smartprep-theme", theme); } catch (e) { /* storage may be disabled */ }
      setThemeLabel();
      window.dispatchEvent(new CustomEvent("smartprep:themechange", { detail: { theme: theme } }));
    });
  }

  // Search is restricted to the current page links rendered by the server for this user's access level.
  var searchDialog = document.getElementById("siteSearch");
  var searchInput = document.getElementById("siteSearchInput");
  var searchOpen = document.getElementById("searchOpen");
  if (searchDialog && searchOpen && searchDialog.showModal) {
    searchOpen.addEventListener("click", function () { searchDialog.showModal(); searchInput.focus(); });
    searchDialog.addEventListener("click", function (e) { if (e.target === searchDialog) { searchDialog.close(); } });
    searchInput.addEventListener("input", function () {
      var query = searchInput.value.trim().toLocaleLowerCase();
      searchDialog.querySelectorAll(".search-results li").forEach(function (li) {
        li.hidden = query && !li.textContent.toLocaleLowerCase().includes(query);
      });
    });
  }

  // Keep the mobile navigation's accessible expanded state in sync with Bootstrap's offcanvas lifecycle.
  var mobileNav = document.getElementById("mobileNav");
  var mobileMenuButton = document.querySelector('.menu-btn[data-bs-target="#mobileNav"]');
  if (mobileNav && mobileMenuButton) {
    mobileNav.addEventListener("show.bs.offcanvas", function () {
      mobileMenuButton.setAttribute("aria-expanded", "true");
      mobileMenuButton.setAttribute("aria-label", "Close menu");
    });
    mobileNav.addEventListener("hidden.bs.offcanvas", function () {
      mobileMenuButton.setAttribute("aria-expanded", "false");
      mobileMenuButton.setAttribute("aria-label", "Open menu");
    });
    mobileNav.querySelectorAll("a[href]").forEach(function (link) {
      link.addEventListener("click", function () {
        if (window.bootstrap) { window.bootstrap.Offcanvas.getOrCreateInstance(mobileNav).hide(); }
      });
    });
  }

  var backTop = document.getElementById("backTop");
  if (backTop) {
    var updateBackTop = function () { backTop.classList.toggle("visible", window.scrollY > 420); };
    window.addEventListener("scroll", updateBackTop, { passive: true });
    updateBackTop();
    backTop.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); });
  }
})();
