from django.db import models
from django.contrib.auth.models import User
import uuid


class Menu(models.Model):
    STATUT_NOURRITURE_CHOICES = [
        ('attente', 'En attente'),
        ('prete', 'Prête'),
        ('terminee', 'Terminée'),
    ]

    titre = models.CharField(max_length=200)
    description = models.TextField()
    prix = models.DecimalField(max_digits=6, decimal_places=2)
    date = models.DateField(auto_now_add=True)
    disponible = models.BooleanField(default=True)
    quantite_disponible = models.IntegerField(default=100)
    image = models.ImageField(upload_to='menus/', null=True, blank=True)
    categorie = models.CharField(max_length=100, default='Plat du jour')
    created_at = models.DateTimeField(auto_now_add=True)

    # ✅ NOUVEAU CHAMP
    statut_nourriture = models.CharField(
        max_length=20,
        choices=STATUT_NOURRITURE_CHOICES,
        default='attente'
    )

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.titre} - {self.date}"


class Ticket(models.Model):
    STATUT_CHOICES = [
        ('actif', 'Actif'),
        ('utilise', 'Utilisé'),
        ('annule', 'Annulé'),
    ]

    numero = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    etudiant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tickets')
    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name='tickets')
    statut = models.CharField(max_length=10, choices=STATUT_CHOICES, default='actif')
    date_achat = models.DateTimeField(auto_now_add=True)
    date_utilisation = models.DateTimeField(null=True, blank=True)
    prix_paye = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        ordering = ['-date_achat']

    def __str__(self):
        return f"Ticket #{str(self.numero)[:8]} - {self.etudiant.username}"

    def get_short_numero(self):
        return str(self.numero).upper()[:8]


class Profil(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    numero_etudiant = models.CharField(max_length=20, unique=True)
    solde = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    telephone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"Profil de {self.user.username}"