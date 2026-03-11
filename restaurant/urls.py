from django.urls import path
from . import views

urlpatterns = [
    # Pages principales
    path('',                          views.accueil,                 name='accueil'),
    path('menus/',                    views.liste_menus,             name='liste_menus'),
    path('mes-tickets/',              views.mes_tickets,             name='mes_tickets'),

    # ── Achat ticket ──────────────────────────────────────────────────────────
    # Page choix quantité
    path('acheter/',                  views.acheter_ticket_direct,   name='acheter_direct'),
    # Bouton "Payer" → envoie à CinetPay
    path('paiement/initier/',         views.initier_paiement_ticket, name='initier_paiement_ticket'),
    # CinetPay renvoie ici après paiement ticket direct
    path('paiement/retour/',          views.retour_paiement,         name='retour_paiement'),
    # Achat depuis la page menus
    path('acheter/<int:menu_id>/',    views.acheter_ticket,          name='acheter_ticket'),
    # CinetPay renvoie ici après paiement menu
    path('paiement/retour-menu/',     views.retour_paiement_menu,    name='retour_paiement_menu'),
    # Webhook CinetPay (notification serveur)
    path('paiement/notification/',    views.notification_cinetpay,   name='notification_cinetpay'),

    # ── Gestion (staff) ───────────────────────────────────────────────────────
    path('gestion/menus/',            views.gestion_menus,           name='gestion_menus'),
    path('gestion/toggle/<int:menu_id>/', views.toggle_disponibilite, name='toggle_disponibilite'),
    path('menu/<int:menu_id>/toggle-nourriture/', views.toggle_nourriture, name='toggle_nourriture'),
    path('validation/',               views.recherche_ticket,        name='recherche_ticket'),
    path('valider/<int:ticket_id>/',  views.valider_ticket,          name='valider_ticket'),
    path('stats/',                    views.statistiques,            name='statistiques'),

    # ── Auth ──────────────────────────────────────────────────────────────────
    path('connexion/',                views.connexion,               name='connexion'),
    path('deconnexion/',              views.deconnexion,             name='deconnexion'),
    path('inscription/',              views.inscription,             name='inscription'),
]