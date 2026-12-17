// Petites améliorations ; tout fonctionne aussi sans JavaScript.
{
  // Changement de ville : recharge le fil directement.
  document.querySelectorAll("[data-autosubmit]").forEach((el) =>
    el.addEventListener("change", () => el.form.submit())
  );

  // Onglet « Recherche » : remonte en haut et ouvre le clavier.
  document.querySelectorAll("[data-focus-search]").forEach((el) =>
    el.addEventListener("click", (e) => {
      const input = document.getElementById("q");
      if (!input) return;
      e.preventDefault();
      window.scrollTo({ top: 0, behavior: "smooth" });
      input.focus({ preventScroll: true });
      input.select();
    })
  );

  // « Enregistrer » sans recharger la page.
  document.addEventListener("submit", async (e) => {
    const form = e.target.closest(".save-form");
    if (!form) return;
    e.preventDefault();
    const btn = form.querySelector("button");
    btn.disabled = true;
    try {
      const res = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { "X-Requested-With": "fetch" },
      });
      if (!res.ok) throw new Error(res.status);
      const data = await res.json();
      document.querySelectorAll(`.save-form[action="${form.getAttribute("action")}"] button`).forEach((b) => {
        b.classList.toggle("on", data.saved);
        b.textContent = data.saved ? "Enregistré" : "Enregistrer";
      });
    } catch (err) {
      form.submit();
    } finally {
      btn.disabled = false;
    }
  });
}
