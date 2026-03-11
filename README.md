# 🍽️ CROU — Plateforme Web de Restauration Universitaire
### Groupe 3 — MIAGE 1

Plateforme Django avec thème **Orange & Blanc**

---

## ⚡ Installation rapide

```bash
# 1. Cloner / extraire le projet
cd restaurant_universitaire

# 2. Créer un environnement virtuel
python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate         # Windows

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Appliquer les migrations
python manage.py makemigrations restaurant
python manage.py migrate

# 5. Créer un superutilisateur (gestionnaire)
python manage.py createsuperuser

# 6. Lancer le serveur
python manage.py runserver
```

Accéder à : **http://127.0.0.1:8000**

---

## 📁 Structure du projet

```
restaurant_universitaire/
├── config/
│   ├── settings.py       # Configuration Django
│   └── urls.py           # URLs principales
├── restaurant/
│   ├── models.py         # Menu, Ticket, Profil
│   ├── views.py          # Logique métier
│   ├── forms.py          # Formulaires
│   └── urls.py           # URLs de l'application
├── templates/
│   └── restaurant/
│       ├── base.html         # Template de base (navbar, footer)
│       ├── accueil.html      # Page d'accueil avec hero
│       ├── menus.html        # Liste des menus
│       ├── acheter_ticket.html
│       ├── mes_tickets.html
│       ├── connexion.html
│       ├── recherche_ticket.html  # Validation au comptoir (staff)
│       ├── gestion_menus.html     # Ajout/gestion menus (staff)
│       └── statistiques.html     # Dashboard stats (staff)
├── static/
│   └── css/
│       └── style.css     # Thème Orange & Blanc
└── requirements.txt
```

---

## 🎨 Thème

- **Couleur principale :** `#FF6B00` (Orange)
- **Fond :** `#FFFAF6` (Blanc cassé chaud)
- **Cartes :** Blanc pur avec ombres douces orangées
- **Police :** Outfit + Playfair Display

---

## 🔐 Accès

| Rôle | Accès |
|------|-------|
| Étudiant | Connexion, menus, achat ticket, mes tickets |
| Gestionnaire (staff) | + Gestion menus, validation tickets, statistiques |
| Admin | Interface Django admin `/admin/` |

---

## 📦 Fonctionnalités

- ✅ Achat de tickets en ligne avec numéro unique UUID
- ✅ Consultation des menus en temps réel
- ✅ Validation des tickets au comptoir (recherche + suppression)
- ✅ Gestion disponibilité / rupture de stock
- ✅ Statistiques (tickets/jour, semaine, mois, revenus)
- ✅ Interface responsive mobile
