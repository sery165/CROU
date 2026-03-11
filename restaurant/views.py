from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Sum
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse
from .models import Menu, Ticket, Profil
from .forms import MenuForm
import datetime
import requests
import json
import uuid


# ─── CONFIG CINETPAY ───────────────────────────────────────────────────────────
CINETPAY_API_KEY  = "VOTRE_API_KEY_CINETPAY"   # ← Remplacez par votre vraie clé
CINETPAY_SITE_ID  = "VOTRE_SITE_ID_CINETPAY"   # ← Remplacez par votre site ID
SITE_URL          = "http://127.0.0.1:8000"     # ← En prod : votre domaine
PRIX_TICKET       = 200
# ───────────────────────────────────────────────────────────────────────────────


def is_gestionnaire(user):
    return user.is_staff or user.is_superuser


def accueil(request):
    menus_du_jour = Menu.objects.filter(
        date=datetime.date.today(),
        disponible=True
    )
    return render(request, 'restaurant/accueil.html', {
        'menus': menus_du_jour,
        'today': datetime.date.today(),
    })


def liste_menus(request):
    # ✅ CORRECTION : affiche TOUS les menus disponibles sans filtre de date
    menus = Menu.objects.filter(disponible=True).order_by('-date')
    return render(request, 'restaurant/menus.html', {'menus': menus})


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE ACHAT TICKET DIRECT
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
def acheter_ticket_direct(request):
    profil = get_object_or_404(Profil, user=request.user)
    return render(request, 'restaurant/acheter_direct.html', {
        'profil': profil,
        'prix': PRIX_TICKET,
    })


# ═══════════════════════════════════════════════════════════════════════════════
#  CINETPAY — INITIER PAIEMENT
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
def initier_paiement_ticket(request):
    if request.method != 'POST':
        return redirect('acheter_direct')

    profil   = get_object_or_404(Profil, user=request.user)
    quantite = max(1, min(20, int(request.POST.get('quantite', 1))))
    total    = quantite * PRIX_TICKET

    transaction_id = str(uuid.uuid4()).replace('-', '')[:20].upper()
    request.session['cp_transaction_id'] = transaction_id
    request.session['cp_quantite']        = quantite
    request.session['cp_total']           = total

    payload = {
        "apikey":               CINETPAY_API_KEY,
        "site_id":              CINETPAY_SITE_ID,
        "transaction_id":       transaction_id,
        "amount":               total,
        "currency":             "XOF",
        "description":          f"{quantite} ticket(s) cantine CROU",
        "return_url":           f"{SITE_URL}/paiement/retour/",
        "customer_name":        request.user.last_name or request.user.username,
        "customer_surname":     request.user.first_name or "",
        "customer_email":       request.user.email or "etudiant@crou.ci",
        "customer_phone_number": profil.telephone or "0700000000",
        "customer_address":     "Abidjan",
        "customer_city":        "Abidjan",
        "customer_country":     "CI",
        "customer_state":       "CI",
        "customer_zip_code":    "00000",
        "channels":             "ALL",
        "metadata":             f"user_{request.user.id}|qty_{quantite}",
    }

    try:
        response = requests.post(
            "https://api-checkout.cinetpay.com/v2/payment",
            json=payload, timeout=15
        )
        data = response.json()
        print("=== CINETPAY RÉPONSE ===", data)  # ← pour debug
        if data.get('code') == '201':
            return redirect(data['data']['payment_url'])
        else:
            messages.error(request, f"Erreur CinetPay : {data.get('message', 'Inconnue')}")
    except Exception as e:
        messages.error(request, f"Impossible de contacter CinetPay : {e}")

    return redirect('acheter_direct')


# ═══════════════════════════════════════════════════════════════════════════════
#  CINETPAY — RETOUR APRÈS PAIEMENT
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
def retour_paiement(request):
    transaction_id = request.session.get('cp_transaction_id')
    quantite       = request.session.get('cp_quantite', 1)
    total          = request.session.get('cp_total', 0)

    if not transaction_id:
        messages.error(request, "Transaction introuvable.")
        return redirect('accueil')

    statut = _verifier_paiement(transaction_id)

    if statut == 'ACCEPTED':
        for _ in range(quantite):
            Ticket.objects.create(
                etudiant=request.user,
                menu=None,
                prix_paye=PRIX_TICKET,
            )
        request.session.pop('cp_transaction_id', None)
        request.session.pop('cp_quantite', None)
        request.session.pop('cp_total', None)

        messages.success(request, f"✅ {quantite} ticket(s) acheté(s) pour {total} FCFA !")
        return redirect('mes_tickets')
    else:
        messages.error(request, "❌ Paiement non confirmé. Veuillez réessayer.")
        return redirect('acheter_direct')


# ═══════════════════════════════════════════════════════════════════════════════
#  CINETPAY — WEBHOOK
# ═══════════════════════════════════════════════════════════════════════════════

@csrf_exempt
def notification_cinetpay(request):
    if request.method != 'POST':
        return HttpResponse(status=405)
    try:
        data           = json.loads(request.body)
        transaction_id = data.get('cpm_trans_id')
        metadata       = data.get('cpm_custom', '')

        statut = _verifier_paiement(transaction_id)

        if statut == 'ACCEPTED' and 'user_' in metadata:
            parts    = metadata.split('|')
            user_id  = int(parts[0].replace('user_', ''))
            quantite = int(parts[1].replace('qty_', '')) if len(parts) > 1 else 1
            user     = User.objects.get(id=user_id)
            for _ in range(quantite):
                Ticket.objects.create(
                    etudiant=user,
                    menu=None,
                    prix_paye=PRIX_TICKET,
                )
        return HttpResponse("OK", status=200)
    except Exception as e:
        return HttpResponse(f"Erreur: {e}", status=500)


def _verifier_paiement(transaction_id):
    try:
        r = requests.post(
            "https://api-checkout.cinetpay.com/v2/payment/check",
            json={
                "apikey":         CINETPAY_API_KEY,
                "site_id":        CINETPAY_SITE_ID,
                "transaction_id": transaction_id,
            },
            timeout=10
        )
        return r.json().get('data', {}).get('status', 'REFUSED')
    except:
        return 'REFUSED'


# ═══════════════════════════════════════════════════════════════════════════════
#  ACHAT TICKET VIA PAGE MENUS
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
def acheter_ticket(request, menu_id):
    menu   = get_object_or_404(Menu, id=menu_id)
    profil = get_object_or_404(Profil, user=request.user)

    if not menu.disponible or menu.quantite_disponible <= 0:
        messages.error(request, "Ce repas n'est plus disponible.")
        return redirect('liste_menus')

    if request.method == 'POST':
        transaction_id = str(uuid.uuid4()).replace('-', '')[:20].upper()
        request.session['cp_transaction_id'] = transaction_id
        request.session['cp_menu_id']         = menu_id

        payload = {
            "apikey":               CINETPAY_API_KEY,
            "site_id":              CINETPAY_SITE_ID,
            "transaction_id":       transaction_id,
            "amount":               int(menu.prix),
            "currency":             "XOF",
            "description":          f"Repas : {menu.titre}",
            "return_url":           f"{SITE_URL}/paiement/retour-menu/",
            "customer_name":        request.user.last_name or request.user.username,
            "customer_surname":     request.user.first_name or "",
            "customer_email":       request.user.email or "etudiant@crou.ci",
            "customer_phone_number": profil.telephone or "0700000000",
            "customer_address":     "Abidjan",
            "customer_city":        "Abidjan",
            "customer_country":     "CI",
            "customer_state":       "CI",
            "customer_zip_code":    "00000",
            "channels":             "ALL",
            "metadata":             f"user_{request.user.id}|menu_{menu_id}",
        }
        try:
            r = requests.post(
                "https://api-checkout.cinetpay.com/v2/payment",
                json=payload, timeout=15
            )
            d = r.json()
            print("=== CINETPAY MENU ===", d)  # ← pour debug
            if d.get('code') == '201':
                return redirect(d['data']['payment_url'])
            else:
                messages.error(request, f"Erreur : {d.get('message')}")
        except Exception as e:
            messages.error(request, f"Erreur : {e}")

    return render(request, 'restaurant/acheter_ticket.html', {
        'menu': menu,
        'profil': profil,
    })


@login_required
def retour_paiement_menu(request):
    transaction_id = request.session.get('cp_transaction_id')
    menu_id        = request.session.get('cp_menu_id')

    if not transaction_id or not menu_id:
        messages.error(request, "Transaction introuvable.")
        return redirect('accueil')

    if _verifier_paiement(transaction_id) == 'ACCEPTED':
        menu   = get_object_or_404(Menu, id=menu_id)
        ticket = Ticket.objects.create(
            etudiant=request.user,
            menu=menu,
            prix_paye=menu.prix
        )
        menu.quantite_disponible -= 1
        if menu.quantite_disponible == 0:
            menu.disponible = False
        menu.save()
        request.session.pop('cp_transaction_id', None)
        request.session.pop('cp_menu_id', None)
        messages.success(request, f"✅ Ticket acheté ! #{ticket.get_short_numero()}")
        return redirect('mes_tickets')
    else:
        messages.error(request, "❌ Paiement non confirmé.")
        return redirect('liste_menus')


# ═══════════════════════════════════════════════════════════════════════════════
#  RESTE DES VUES
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
def mes_tickets(request):
    tickets = Ticket.objects.filter(etudiant=request.user, statut='actif')
    return render(request, 'restaurant/mes_tickets.html', {'tickets': tickets})


@user_passes_test(is_gestionnaire)
def recherche_ticket(request):
    ticket = None
    if request.method == 'POST':
        numero = request.POST.get('numero', '').strip()
        try:
            ticket = Ticket.objects.get(numero__icontains=numero, statut='actif')
        except Ticket.DoesNotExist:
            messages.error(request, "Ticket introuvable ou déjà utilisé.")
    return render(request, 'restaurant/recherche_ticket.html', {'ticket': ticket})


@user_passes_test(is_gestionnaire)
def valider_ticket(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    if ticket.statut == 'actif':
        ticket.statut = 'utilise'
        ticket.date_utilisation = timezone.now()
        ticket.save()
        messages.success(request, f"Ticket #{ticket.get_short_numero()} validé.")
    return redirect('recherche_ticket')


@user_passes_test(is_gestionnaire)
def gestion_menus(request):
    menus = Menu.objects.all()
    if request.method == 'POST':
        form = MenuForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Menu ajouté avec succès !")
            return redirect('gestion_menus')
    else:
        form = MenuForm()
    return render(request, 'restaurant/gestion_menus.html', {
        'menus': menus,
        'form': form,
    })


@user_passes_test(is_gestionnaire)
def toggle_disponibilite(request, menu_id):
    menu = get_object_or_404(Menu, id=menu_id)
    menu.disponible = not menu.disponible
    menu.save()
    return redirect('gestion_menus')


@login_required
def toggle_nourriture(request, menu_id):
    if request.method == 'POST':
        menu = get_object_or_404(Menu, id=menu_id)
        data = json.loads(request.body)
        menu.statut_nourriture = data.get('etat', 'attente')
        menu.save()
        return JsonResponse({'success': True})
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)


@user_passes_test(is_gestionnaire)
def statistiques(request):
    today = datetime.date.today()
    tickets_jour    = Ticket.objects.filter(date_achat__date=today).count()
    tickets_semaine = Ticket.objects.filter(
        date_achat__date__gte=today - datetime.timedelta(days=7)
    ).count()
    tickets_mois    = Ticket.objects.filter(
        date_achat__year=today.year,
        date_achat__month=today.month
    ).count()
    revenus_jour = Ticket.objects.filter(
        date_achat__date=today
    ).aggregate(total=Sum('prix_paye'))['total'] or 0
    menus_populaires = Menu.objects.annotate(
        nb_tickets=Count('tickets')
    ).order_by('-nb_tickets')[:5]

    return render(request, 'restaurant/statistiques.html', {
        'tickets_jour':     tickets_jour,
        'tickets_semaine':  tickets_semaine,
        'tickets_mois':     tickets_mois,
        'revenus_jour':     revenus_jour,
        'menus_populaires': menus_populaires,
    })


def connexion(request):
    if request.method == 'POST':
        user = authenticate(
            request,
            username=request.POST['username'],
            password=request.POST['password']
        )
        if user:
            login(request, user)
            return redirect('accueil')
        else:
            messages.error(request, "Identifiants invalides.")
    return render(request, 'restaurant/connexion.html')


def deconnexion(request):
    logout(request)
    return redirect('accueil')


def inscription(request):
    if request.method == 'POST':
        username  = request.POST.get('username', '').strip()
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')
        email     = request.POST.get('email', '').strip()

        if password1 != password2:
            messages.error(request, "Les mots de passe ne correspondent pas.")
        elif User.objects.filter(username=username).exists():
            messages.error(request, "Ce nom d'utilisateur est déjà pris.")
        else:
            user = User.objects.create_user(
                username=username,
                password=password1,
                email=email
            )
            Profil.objects.create(user=user, solde=0)
            messages.success(request, "Compte créé ! Connectez-vous.")
            return redirect('connexion')

    return render(request, 'restaurant/inscription.html')