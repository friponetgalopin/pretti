// Utilitaires globaux + composants Alpine.
// Build CSP d'Alpine : les attributs x-* ne contiennent que des noms de propriétés ou de méthodes ;
// toute logique vit ici, dans des composants nommés (Alpine.data). Pas de hx-on, pas de onclick.

document.addEventListener("alpine:init", () => {
  // Toast : window.dispatchEvent(new CustomEvent("toast", { detail: "Enregistré" }))
  Alpine.data("toast", () => ({
    visible: false,
    message: "",
    timer: null,
    show(event) {
      this.message = event.detail.value ?? event.detail;  // htmx (HX-Trigger) emballe le texte dans { value }
      this.visible = true;
      clearTimeout(this.timer);
      this.timer = setTimeout(() => (this.visible = false), 5000);
    },
  }));

  // Adresse : toucher une suggestion remplit le champ.
  Alpine.data("address", () => ({
    pick(event) {
      const button = event.target.closest("button");
      if (!button) return;
      this.$refs.input.value = button.dataset.label;
      this.$refs.list.replaceChildren();
      this.$refs.input.focus();
    },
  }));

  // Photo d'un objet : aperçu avant l'envoi, et refus tout de suite si elle dépasse la limite du serveur (main.py).
  Alpine.data("photo", () => ({
    url: "",
    error: "",
    get empty() { return !this.url; },
    preview(event) {
      const file = event.target.files[0];
      URL.revokeObjectURL(this.url);
      this.url = this.error = "";
      if (!file) return;
      if (file.size > 14.5 * 1024 * 1024) {
        this.error = "Cette photo est trop lourde (15 Mo au maximum). Choisis-en une autre.";
        event.target.value = "";
      } else {
        this.url = URL.createObjectURL(file);
      }
    },
  }));

  // Confirmation avant un formulaire irréversible ; le texte est dans data-confirm.
  Alpine.data("confirmation", () => ({
    ask(event) {
      if (!confirm(event.target.dataset.confirm)) event.preventDefault();
    },
  }));

  // Encart d'installation : bouton natif (Android) ou instruction (iOS) ; jamais dans l'app installée ni après un refus.
  Alpine.data("install", () => ({
    native: false,
    ios: false,
    get visible() { return this.native || this.ios; },
    init() {
      if (matchMedia("(display-mode: standalone)").matches || localStorage.getItem("install-refus")) return;
      this.ios = /iPhone|iPad/.test(navigator.userAgent);
      this.native = Boolean(installPrompt);
      window.addEventListener("install-pret", () => (this.native = true));
    },
    async add() {
      installPrompt.prompt();
      await installPrompt.userChoice;
      this.native = false;
    },
    dismiss() {
      localStorage.setItem("install-refus", "1");
      this.native = this.ios = false;
    },
  }));
});

// Le navigateur peut proposer l'installation avant qu'Alpine soit prêt : on garde l'événement.
let installPrompt = null;
window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  installPrompt = event;
  window.dispatchEvent(new Event("install-pret"));
});

// Formulaires classiques : le bouton montre l'attente, et un double appui n'envoie rien deux fois.
document.addEventListener("submit", (event) => {
  if (event.defaultPrevented) return;
  if (event.target.ariaBusy === "true") return event.preventDefault();
  event.target.ariaBusy = "true";
});
window.addEventListener("pageshow", () => document.querySelectorAll("form[aria-busy]").forEach((f) => (f.ariaBusy = null)));

// Message laissé par la page précédente (web.flash) : montré une fois, une fois Alpine prêt.
document.addEventListener("alpine:initialized", () => {
  const flash = document.cookie.match(/(?:^|; )flash=([^;]*)/);
  if (!flash) return;
  document.cookie = "flash=; max-age=0; path=/";
  toast(decodeURIComponent(flash[1].replaceAll('"', "")));
});

// Erreurs HTMX → toast (le serveur renvoie un texte court pour les requêtes HTMX en erreur).
const toast = (message) => window.dispatchEvent(new CustomEvent("toast", { detail: message }));
document.addEventListener("htmx:responseError", (e) => toast(e.detail.xhr.responseText || "Erreur"));
document.addEventListener("htmx:sendError", () => toast("Pas de connexion. Vérifie ton réseau puis réessaie."));

// PWA : service worker (HTTPS ou localhost uniquement).
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}
