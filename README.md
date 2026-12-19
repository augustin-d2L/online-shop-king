# Shop King

> Des pièces que tout le monde connaît et que personne ne possède. Du moins, officiellement.

Shop King est une boutique en ligne **fictive** réalisée avec Django. Elle « vend » des pièces de musée : couronnes, sceptres, trônes, tableaux… Tout est faux : aucune pièce n'est à vendre et le paiement passe par le bac à sable de PayPal, donc aucun argent réel ne circule.

Projet d'équipe réalisé dans le cadre du cours **Programmation web et sécurité (420-E60-CH)** au Cégep de Chicoutimi, automne 2026.

---

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Captures d'écran](#captures-décran)
- [Modèle de données](#modèle-de-données)
- [Technologies](#technologies)
- [Installation](#installation)
- [Données de démonstration](#données-de-démonstration)
- [Paiement PayPal (mode test)](#paiement-paypal-mode-test)
- [Tests](#tests)
- [Structure du projet](#structure-du-projet)
- [Équipe](#équipe)
- [Crédits](#crédits)

---

## Fonctionnalités

### Côté client

| Page | Adresse | Ce qu'on y fait |
|---|---|---|
| Accueil | `/` | Catégories, pièces en promotion et nouveautés |
| Boutique | `/shop/` | Recherche par nom, filtre par catégorie ou promotion, tri par prix, pagination (16 pièces par page) |
| Fiche produit | `/product/<id>/` | Galerie d'images, choix de la variante, prix normal et prix remisé, stock, choix de la quantité |
| Panier | `/panier/` | Modifier les quantités, retirer un article, sous-total, TPS, TVQ et total, paiement PayPal |
| Contact | `/contact/` | Formulaire envoyé par courriel à la boutique |
| À propos | `/a-propos/` | L'histoire (inventée) de la maison et les coulisses du projet |
| Connexion / inscription | `/login`, `/register` | Création de compte avec courriel de bienvenue |
| Mon compte | `/account` | Modifier ses informations et son adresse, changer son mot de passe |

**Les variantes.** Un produit peut exister en plusieurs variantes, par exemple une couronne en or ou en argent, en taille S ou M. Chaque variante a son propre prix, son propre stock, son propre code SKU et ses propres images. Sur la fiche produit, le client choisit ses options sous forme de pastilles :
- les combinaisons qui n'existent pas sont grisées ;
- le prix, le stock et le bouton d'ajout se mettent à jour à chaque choix ;
- au chargement, la variante la moins chère en stock est présélectionnée.

**Les promotions.** Une remise peut être un montant fixe ou un pourcentage, et dure entre une date de début et une date de fin. Elle s'applique soit à des variantes précises, soit à des catégories entières. Si plusieurs remises touchent la même variante, c'est la plus avantageuse pour le client qui est retenue. L'ancien prix est alors affiché barré.

**Le panier.** Il est enregistré en base de données : c'est une commande au statut « panier », liée au compte du client. Il est donc conservé d'une visite à l'autre et d'un appareil à l'autre. Les taxes sont calculées avec les taux stockés dans la configuration : `TAX0` pour la TPS, `TAX1` pour la TVQ.

**Le paiement.** Il passe par PayPal en mode test. Une fois le paiement confirmé :
- le stock des variantes achetées diminue ;
- la commande passe au statut « payé » ;
- un courriel de confirmation est envoyé au client.

### Administration (`/admin/`)

- **Produits** : image principale, variantes et catégories modifiables directement dans la fiche du produit.
- **Variantes** :
  - une liste déroulante par attribut du produit (couleur, taille…) ;
  - choix des images existantes sous forme de vignettes, et ajout de plusieurs images d'un coup ;
  - stock modifiable directement depuis la liste ;
  - filtres par disponibilité et par catégorie.

  La dernière variante d'un produit ne peut pas être supprimée.
- **Promotions** :
  - colonne et filtre « En cours » ;
  - tri par date de début, du plus récent au plus ancien ;
  - double liste pour associer les variantes ou les catégories ;
  - un formulaire qui refuse une remise appliquée à la fois à des variantes et à des catégories.
- **Catégories** : l'image est obligatoire. Une catégorie qui contient encore des produits ne peut pas être supprimée : l'admin affiche la liste des produits qui la bloquent.
- **Attributs, clients, commandes, configuration** : chaque section a ses listes, ses filtres et ses liens entre objets liés.
- **Historique** : toutes les modifications sont conservées (django-simple-history), consultables avec le bouton « Historique » de chaque fiche.
- **Tentatives de connexion** : les pages de django-axes montrent les connexions réussies et échouées, ainsi que les comptes bloqués.

Les fichiers images sont nettoyés automatiquement (`signals.py`). Une image remplacée ou supprimée est effacée du disque dès que plus aucun produit ni aucune variante ne l'utilise.

### Sécurité

- **Secrets hors du code** : mots de passe, clés et identifiants sont lus depuis un fichier `.env`, qui n'est jamais commité.
- **Connexion chiffrée** à la base de données MySQL (`ssl_mode REQUIRED`).
- **Protection CSRF** sur tous les formulaires.
- **Le serveur ne fait pas confiance au navigateur.** Pour le panier, le navigateur envoie seulement un identifiant et une quantité. Le serveur vérifie lui-même :
  - que la ligne appartient bien au panier du client connecté ;
  - que le stock est suffisant, en comptant ce qui est déjà dans le panier ;
  - les prix et les taxes, qu'il recalcule à partir de la base.
- **Les actions qui modifient des données n'acceptent que le POST**, et chaque action est suivie d'une redirection.
- **Paiement protégé contre les achats simultanés** :
  - tout se fait dans une transaction, avec un verrou (`select_for_update`) sur le panier et le stock ;
  - deux clients ne peuvent donc pas acheter la dernière pièce en même temps ;
  - le montant est vérifié auprès de PayPal **avant** de prendre l'argent.
- **Limite de tentatives de connexion** (django-axes) : un compte est bloqué pendant 1 heure après 5 échecs.
- **Validateurs de mot de passe** de Django : longueur minimale, mots de passe trop courants refusés, etc.
- **Journalisation** des événements importants dans `logs/django.log` : paiements, courriels, suppressions refusées.

---

## Captures d'écran

| Accueil | Boutique |
|---|---|
| ![Accueil](documentation/screenshots/accueil.png) | ![Boutique](documentation/screenshots/boutique.png) |

| Fiche produit | Panier |
|---|---|
| ![Fiche produit](documentation/screenshots/produit.png) | ![Panier](documentation/screenshots/panier.png) |

| Administration des variantes | Administration des promotions |
|---|---|
| ![Admin variante](documentation/screenshots/admin-variante.png) | ![Admin promotions](documentation/screenshots/admin-promotions.png) |

---

## Modèle de données

Les diagrammes complets sont dans le dossier `documentation/` : le MCD (`MCD.jpg`) et le MLD (`MLD.jpg`).

```mermaid
erDiagram
    Product ||--o{ ProductVariant : "se décline en"
    Product }o--o| ProductImage : "image principale"
    Product }o--o{ Attribute : "utilise"
    Attribute ||--o{ AttributeValue : "a pour valeurs"
    ProductVariant }o--o{ AttributeValue : "est définie par"
    ProductVariant }o--o{ ProductImage : "illustrée par"
    Category }o--o{ Product : "regroupe"
    Discount }o--o{ ProductVariant : "s'applique à"
    Discount }o--o{ Category : "s'applique à"
    Client ||--o{ Order : "passe"
    Order ||--|{ OrderLine : "contient"
    OrderLine }o--|| ProductVariant : "concerne"
```

| Modèle | Rôle |
|---|---|
| `Product` | La pièce telle qu'on la présente : nom, description, image principale |
| `ProductVariant` | Ce qu'on achète vraiment : prix, stock, code SKU, images, valeurs d'attributs |
| `Attribute` / `AttributeValue` | Les options possibles, par exemple *Matière* → *Or*, *Argent* |
| `Category` | Regroupe les produits (un produit peut être dans plusieurs catégories) |
| `Discount` | Une promotion, en montant fixe ou en pourcentage, sur des variantes ou des catégories |
| `Order` / `OrderLine` | Une commande et ses lignes. Une commande au statut `CART` est le panier : un seul panier par client, garanti en base de données |
| `Client` | L'utilisateur (remplace le modèle `User` de Django), avec son adresse |
| `Config` | Les réglages modifiables depuis l'admin, comme les taux de taxes `TAX0` et `TAX1` |

Les règles importantes sont vérifiées par la base elle-même, sous forme de contraintes :
- un prix ne peut pas être négatif ;
- la fin d'une promotion doit être après son début ;
- un pourcentage ne peut pas dépasser 100 ;
- une même variante n'apparaît qu'une fois par commande ;
- une commande qui n'est plus un panier doit avoir une date.

---

## Technologies

- **Python 3.12** et **Django 5.2**
- **MySQL**, avec le connecteur `mysqlclient`
- **Bootstrap 5**, une feuille de style maison (`static/css/styles.css`) et du JavaScript sans bibliothèque
- **django-environ** : variables d'environnement
- **django-simple-history** : historique des modifications
- **django-axes** : protection contre les attaques par force brute
- **django-anymail** et **Resend** : envoi des courriels
- **PayPal REST API** (bac à sable) : paiement
- **Pillow** : traitement des images

---

## Installation

### Prérequis

- **Python 3.12.** Python 3.14 ne fonctionne pas : il n'existe pas encore de version précompilée de `mysqlclient` 2.2.7 pour Python 3.14 sous Windows, et l'installation échoue (erreur `mysql.h` introuvable).
- Une base de données **MySQL** accessible.
- Git.

### Étapes (Windows, PowerShell)

```powershell
# 1. Récupérer le projet
git clone https://github.com/augustin-d2L/online-shop-king.git
cd online-shop-king

# 2. Créer et activer l'environnement virtuel avec Python 3.12
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version          # doit afficher Python 3.12.x

# 3. Installer les dépendances
python -m pip install -r requirements.txt

# 4. Créer le fichier .env à partir du modèle, puis le remplir (voir ci-dessous)
Copy-Item .env.example .env

# 5. Créer les tables
python manage.py migrate

# 6. (Optionnel) Charger les données de démonstration
python manage.py loaddata seed

# 7. Créer un compte administrateur
python manage.py createsuperuser

# 8. Lancer le serveur
python manage.py runserver
```

Le site est ensuite accessible à l'adresse **http://127.0.0.1:8000/**, et l'administration à **http://127.0.0.1:8000/admin/**.

Utilise bien `127.0.0.1` et non `localhost` : seule la première adresse figure dans `ALLOWED_HOSTS`.

### Variables du fichier `.env`

| Variable | Exemple | Rôle |
|---|---|---|
| `DATABASE_URL` | `mysql://utilisateur:motdepasse@hote:3306/nom_base` | Connexion à la base MySQL |
| `SECRET_KEY` | une longue chaîne aléatoire | Clé secrète de Django |
| `DEBUG` | `True` en développement, `False` en production | Affiche les pages d'erreur détaillées |
| `RESEND_API_KEY` | `re_…` | Clé d'API Resend, pour l'envoi des courriels |
| `FROM_MAIL_CONTACT` | `"Shop King <noreply@domaine.com>"` | Expéditeur des courriels |
| `TO_MAIL_CONTACT` | `contact@domaine.com` | Destinataire des messages du formulaire de contact |
| `PAYPAL_CLIENT_ID` | | Identifiant de l'application PayPal (bac à sable) |
| `PAYPAL_CLIENT_SECRET` | | Secret de l'application PayPal (bac à sable) |

> ⚠️ Ne commitez jamais le fichier `.env`. Il est déjà exclu par `.gitignore`. Évitez aussi de copier ou de partager les pages d'erreur de Django quand `DEBUG=True` : elles affichent la variable `DATABASE_URL`, mot de passe compris.

---

## Données de démonstration

La commande `python manage.py loaddata seed` charge le fichier `shopKingApp/fixtures/seed.json`. Il contient :

- 23 produits et 42 variantes, avec leurs 23 images (dans `media/seed/`) ;
- 6 catégories, 3 attributs et 11 valeurs d'attributs ;
- 5 promotions ;
- 4 clients de démonstration (`arthur`, `alienor`, `louis`, `isabelle`) et 8 commandes ;
- les taux de taxes du Québec : `TAX0` = 5 % (TPS) et `TAX1` = 9,975 % (TVQ).

Les mots de passe des clients de démonstration ne sont pas documentés. Pour se connecter avec l'un d'eux, il faut d'abord lui en donner un :

```powershell
python manage.py changepassword arthur
```

Si vous n'utilisez pas les données de démonstration, créez quand même les deux taux de taxes dans **Admin → Configurations** (clés `TAX0` et `TAX1`, valeurs `5` et `9.975`). Sans eux, le panier ne peut pas calculer les taxes.

---

## Paiement PayPal (mode test)

Le site n'utilise que le **bac à sable** de PayPal (`api-m.sandbox.paypal.com`). Aucun argent réel ne peut être prélevé.

1. Créer une application REST sur [developer.paypal.com](https://developer.paypal.com/), dans l'onglet *Sandbox*.
2. Copier son *Client ID* et son *Secret* dans les variables `PAYPAL_CLIENT_ID` et `PAYPAL_CLIENT_SECRET` du `.env`.
3. Payer avec un **compte acheteur de test**, que PayPal crée automatiquement dans *Sandbox → Accounts*.

Tant que `PAYPAL_CLIENT_ID` est vide, le bouton de paiement ne s'affiche pas dans le panier. Le reste du site fonctionne normalement.

---

## Tests

```powershell
python manage.py test shopKingApp
```

Les tests utilisent automatiquement une base **SQLite en mémoire**. Ils ne touchent jamais à la base MySQL et n'ont pas besoin du réseau. Ils couvrent :

- les modèles et leurs contraintes ;
- les formulaires ;
- les vues ;
- l'administration ;
- le changement de mot de passe ;
- le paiement PayPal (appels à PayPal simulés).

---

## Structure du projet

```
online-shop-king/
├── shopKingProject/          # Configuration Django (settings.py, urls.py)
├── shopKingApp/
│   ├── models.py             # Tous les modèles et leurs contraintes
│   ├── signals.py            # Nettoyage automatique des images
│   ├── forms.py              # Formulaires du site (contact, inscription, compte)
│   ├── admin_forms.py        # Formulaires de l'administration
│   ├── admin/                # Une page d'administration par modèle (+ django-axes)
│   ├── views/
│   │   ├── default_views.py  # Accueil, boutique, fiche produit, à propos
│   │   ├── cart_view.py      # Ajout, modification et retrait d'articles du panier
│   │   ├── paypal_view.py    # Création et capture du paiement
│   │   ├── account_views.py  # Connexion, inscription, compte, mot de passe
│   │   └── contact_view.py   # Formulaire de contact
│   ├── templates/
│   │   ├── shopKingApp/      # Pages du site
│   │   └── emails/           # Courriels (inscription, contact, commande)
│   ├── fixtures/seed.json    # Données de démonstration
│   ├── migrations/
│   └── tests/
├── templates/base.html       # Gabarit commun (en-tête, menu, pied de page)
├── static/
│   ├── css/                  # styles.css (site) et admin_variant_images.css
│   ├── js/                   # Choix des variantes et galerie d'images
│   └── img/                  # Image par défaut, favicon
├── media/                    # Images téléversées (produits, catégories, seed)
├── documentation/            # MCD, MLD (et anciennes versions dans old/)
├── mockups/                  # Maquettes HTML statiques réalisées avant le développement
├── logs/                     # Journal de l'application (non commité)
├── requirements.txt
└── .env.example              # Modèle du fichier .env
```

---

## Équipe

Le diagramme de la base de données et la configuration de l'environnement ont été faits à trois. Pour le reste, chacun a pris en charge sa partie :

| Membre | Partie |
|---|---|
| **Thomas** | Catégories, attributs, clients, commandes et configuration. Gestion des utilisateurs (inscription, connexion, compte, mot de passe), page de contact et envoi des courriels |
| **Lucas** | Produits et leurs images, données de démonstration. En-tête, menu, pied de page, page d'accueil et recherche. Paiement PayPal |
| **Augustin** | Écriture des modèles, promotions, variantes et leurs valeurs d'attributs. Fiche produit, panier et page À propos |

---

## Crédits

Les photos des pièces proviennent de **Wikimedia Commons**. Elles sont dans le domaine public ou sous licence Creative Commons. L'auteur, la licence et la source de chaque image sont indiqués dans [`media/seed/CREDITS.md`](media/seed/CREDITS.md).

*Shop King est un projet étudiant. Toutes les pièces présentées sont bien à leur place, au musée.*
