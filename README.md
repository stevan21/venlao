# Venlao

Application d’inspiration beauté et mode féminine, à la manière de Pinterest. Les professionnelles publient leurs créations avec leurs prix, leurs délais et leurs coordonnées. Les clientes parcourent les créations et contactent directement les pros sur WhatsApp. Le lancement se fait à Yaoundé, mais les créations des autres villes restent visibles.

Seuls cinq métiers peuvent ouvrir un espace pro :
- couturières ;
- prothésistes ongulaires ;
- expertes en extensions de cils ;
- spécialistes du microblading et du shading ;
- fabricantes de produits cosmétiques.

## Démarrer en local (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate          # crée la base et les 5 villes
.\.venv\Scripts\python manage.py seed_demo        # facultatif : 11 pros et 19 créations d'exemple
.\.venv\Scripts\python manage.py createsuperuser  # compte d'administration
.\.venv\Scripts\python manage.py runserver
```

Ensuite, ouvrez http://127.0.0.1:8000. L’administration se trouve sur http://127.0.0.1:8000/admin/.

Pour se connecter en tant que pro d’exemple : numéro `655500101`, mot de passe `nyanga-demo-2026`.
La commande `seed_demo --reset` supprime toutes les données d’exemple.

Pour lancer les tests : `.\.venv\Scripts\python manage.py test`

## Organisation

| Dossier | Rôle |
|---|---|
| `config/` | Réglages, URL principales |
| `accounts/` | Comptes (identifiant = numéro de téléphone), villes, profils pro, métiers autorisés |
| `creations/` | Créations, favoris, contacts WhatsApp, fil, espace pro, données d’exemple |
| `templates/` | Pages HTML (gabarits Django) |
| `static/` | CSS et petit JavaScript (l’enregistrement d’un favori sans rechargement) |
| `prototype/` | Maquette HTML d’origine, pour référence |

## Fonctionnement

- **Connexion par numéro de téléphone.** Toutes les façons de saisir un numéro sont acceptées : un numéro camerounais à 9 chiffres reçoit automatiquement l’indicatif +237.
- **Fil.** Il affiche par défaut la ville marquée « par défaut » dans l’admin (Yaoundé). Sous ces résultats, une section « Ailleurs » montre les autres villes. On peut filtrer par métier, faire une recherche et charger 30 créations par page.
- **Contact.** Le bouton « Écrire sur WhatsApp » passe par `/creation/<id>/whatsapp/`. Ce passage enregistre le contact pour les statistiques de la pro, puis ouvre WhatsApp avec un message qui cite la création.
- **Photos.** Elles sont redressées, réduites à 1 600 px au maximum et converties en JPEG, ce qui les rend légères sur les connexions mobiles.
- **Espace pro.** La pro peut publier, modifier, masquer ou supprimer ses créations. Elle voit aussi ses statistiques : contacts sur 30 jours et nombre d’enregistrements.
- **Modération (admin).** L’admin peut vérifier une pro (badge « vérifiée ») ou la suspendre, ce qui masque son profil et ses créations. Il peut aussi masquer une création précise.
- **Villes.** On ajoute ou réordonne les villes dans l’admin.

## Mise en production

Variables d’environnement à définir :
- `DJANGO_SECRET_KEY` : une clé longue et aléatoire ;
- `DJANGO_DEBUG=0` ;
- `DJANGO_ALLOWED_HOSTS=nyanga.cm,www.nyanga.cm` ;
- `DJANGO_CSRF_TRUSTED_ORIGINS=https://nyanga.cm`.

Avant chaque mise en ligne, lancez `python manage.py collectstatic`, puis `python manage.py migrate`.

Ce qu’il reste à prévoir pour la production :
- passer de SQLite à PostgreSQL ;
- utiliser un serveur WSGI (gunicorn) derrière nginx ;
- servir les dossiers `media/` et `staticfiles/` par nginx, ou stocker les photos sur un service objet (S3 ou équivalent).
