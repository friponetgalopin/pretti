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
      this.message = event.detail;
      this.visible = true;
      clearTimeout(this.timer);
      this.timer = setTimeout(() => (this.visible = false), 3500);
    },
  }));
});

// Erreurs HTMX → toast (le serveur renvoie un texte court pour les requêtes HTMX en erreur).
const toast = (message) => window.dispatchEvent(new CustomEvent("toast", { detail: message }));
document.addEventListener("htmx:responseError", (e) => toast(e.detail.xhr.responseText || "Erreur"));
document.addEventListener("htmx:sendError", () => toast("Connexion impossible"));

// PWA : service worker (HTTPS ou localhost uniquement).
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}
