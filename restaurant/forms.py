from django import forms
from .models import Menu, Ticket


class MenuForm(forms.ModelForm):
    class Meta:
        model = Menu
        fields = ['titre', 'description', 'prix', 'quantite_disponible', 'categorie', 'image']
        widgets = {
            'titre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nom du plat'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Description du plat'}),
            'prix': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'quantite_disponible': forms.NumberInput(attrs={'class': 'form-control'}),
            'categorie': forms.TextInput(attrs={'class': 'form-control'}),
        }


class AchatTicketForm(forms.Form):
    menu_id = forms.IntegerField(widget=forms.HiddenInput)


class RechercheTicketForm(forms.Form):
    numero = forms.CharField(
        max_length=36,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Entrez le numéro de ticket...',
            'autofocus': True,
        })
    )
