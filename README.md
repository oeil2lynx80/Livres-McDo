# Bibliothèque Happy Meal

Application familiale (PWA) pour suivre la collection des livres distribués par McDonald's France avec le Happy Meal : « Un livre ou un jouet », Mercredis à lire, albums sous licence et opérations spéciales.

> **Application non officielle**, sans lien avec McDonald's ni les éditeurs. Usage familial privé.
> Titres, marques et couvertures © leurs ayants droit. Code © 2026, tous droits réservés.

## Ce que fait l'application

- Catalogue par collection, recherche, statuts (manquant, recherché, possédé, en double), état du livre, date, lieu, prix, notes et photo de couverture.
- Inventaire partagé entre les téléphones de la famille (synchronisation automatique, utilisable hors connexion).
- Classement des livres détectés automatiquement dans la bonne collection.

## Comment ça marche

| Élément | Rôle |
|---|---|
| `index.html`, `sw.js`, `manifest.webmanifest`, icônes | L'application, hébergée par GitHub Pages |
| `catalog.json` | Le catalogue (collections et titres) |
| `covers.json` | Correspondances livre → couverture (ISBN ou identifiant Open Library) |
| `veille.py` + `.github/workflows/veille.yml` | Robot hebdomadaire : cherche les nouveautés dans Open Library, met à jour le catalogue et les couvertures |
| Supabase | Comptes, familles et inventaire. Chaque famille ne voit que ses propres données (règles RLS) |

## Sécurité et données personnelles

- Le dépôt est public mais ne contient **aucune donnée personnelle** : seulement le catalogue et le code.
- L'inventaire est stocké dans Supabase, protégé par l'authentification et des règles d'accès par famille.
- La clé Supabase présente dans `index.html` est une clé **publique** (« publishable »), conçue pour cela. Ne jamais y mettre ni publier la clé « secret » ou « service_role ».
- Pour fermer les inscriptions une fois la famille réunie : Supabase, Authentication, Sign In / Providers, désactiver « Allow new users to sign up ».

## Mettre à jour l'application

1. Remplacer le fichier concerné sur GitHub (« Add file », « Upload files »).
2. Attendre environ 2 minutes, puis fermer et rouvrir l'application deux fois.

## Sauvegarde

L'inventaire est dans Supabase. Pour en garder une copie : Supabase, Table Editor, table `items`, puis « Export » (CSV).
