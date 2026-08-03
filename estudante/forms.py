from django import forms
from django.utils import timezone
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, Field, Submit, HTML, Fieldset
from custom.models import Ano, Turma
from .models import Estudante, EstudanteClasse, EstudanteTransfer


class EstudanteForm(forms.ModelForm):
    class Meta:
        model = Estudante
        fields = [
            'numero_estudante', 'emis', 'nome', 'sexu',
            'data_moris', 'fatin_moris', 'nacionalidade',
            'distrito', 'subdistrito', 'suco', 'aldeia',
            'kontatu', 'hela_fatin',
            'is_active', 'is_transfer', 'data_matricula',
            'imagem',
        ]
        widgets = {
            'data_moris': forms.DateInput(attrs={'type': 'date'}),
            'data_matricula': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Fieldset(
                'Identidade Pessoal',
                Row(
                    Column('nome', css_class='col-md-6'),
                    Column('sexu', css_class='col-md-3'),
                    Column('data_moris', css_class='col-md-3'),
                ),
                Row(
                    Column('fatin_moris', css_class='col-md-6'),
                    Column('hela_fatin', css_class='col-md-6'),
                ),
                Row(
                    Column('nacionalidade', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                'Informasaun',
                Row(
                    Column('numero_estudante', css_class='col-md-4'),
                    Column('emis', css_class='col-md-4'),
                    Column('data_matricula', css_class='col-md-4'),
                ),
            ),
            Fieldset(
                'Naturalidade',
                Row(
                    Column('distrito', css_class='col-md-6'),
                    Column('subdistrito', css_class='col-md-6'),
                ),
                Row(
                    Column('suco', css_class='col-md-6'),
                    Column('aldeia', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                'Kontatu',
                Row(
                    Column('kontatu', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                'Situasaun Atual',
                Row(
                    Column('is_active', css_class='col-md-4'),
                    Column('is_transfer', css_class='col-md-4'),
                ),
            ),
            Fieldset(
                'Foto',
                'imagem',
            ),
            Submit('submit', 'Salva', css_class='btn btn-primary'),
            HTML('<a href="javascript:history.back()" class="btn btn-outline-secondary ms-2">Kansela</a>'),
        )


class EstudanteClasseForm(forms.ModelForm):
    class Meta:
        model = EstudanteClasse
        fields = [
            'ano', 'departamentu', 'classe', 'turma',
            'data_enrollment', 'is_mid_year_transfer', 
            # 'starting_period',
        ]
        widgets = {
            'data_enrollment': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        active_year = Ano.objects.filter(is_active=True).first()
        if active_year:
            self.fields['ano'].initial = active_year
            self.fields['ano'].disabled = True
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('ano', css_class='col-md-6'),
                Column('departamentu', css_class='col-md-6'),
            ),
            Row(
                Column('classe', css_class='col-md-6'),
                Column('turma', css_class='col-md-6'),
            ),
            Row(
                Column('data_enrollment', css_class='col-md-4'),
                # Column('starting_period', css_class='col-md-4'),
                Column('is_mid_year_transfer', css_class='col-md-4'),
            ),
            Submit('submit', 'Matrikula', css_class='btn btn-primary'),
            HTML('<a href="javascript:history.back()" class="btn btn-outline-secondary ms-2">Kansela</a>'),
        )


class ReinskrisaunBulkTurmaForm(forms.Form):
    """Mode B bulk-reinskrisaun form — deliberately has no Classe/Departamentu field.

    The target classe for this action always comes from the drill-down URL the
    admin is already on, never from user input, so a wrong-classe mistake is
    structurally impossible rather than merely validated against.
    """
    turma = forms.ModelChoiceField(queryset=Turma.objects.all(), label='Turma')
    data_enrollment = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        initial=timezone.now,
        label='Data Enrollment',
    )
    is_mid_year_transfer = forms.BooleanField(required=False, label="Transfere iha klaran tinan?")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        # Rendered inside a <form> the template already provides (a modal needs
        # the outer <form> in place before JS injects hidden ec_ids inputs),
        # so crispy must not also emit its own <form> tag here.
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Row(
                Column('turma', css_class='col-md-6'),
                Column('data_enrollment', css_class='col-md-6'),
            ),
            'is_mid_year_transfer',
        )


class EstudanteTransferForm(forms.ModelForm):
    class Meta:
        model = EstudanteTransfer
        fields = [
            'tipo', 'from_eskola', 'ba_eskola',
            'data_transfer', 'data_aseita', 'obs',
        ]
        widgets = {
            'data_transfer': forms.DateInput(attrs={'type': 'date'}),
            'data_aseita': forms.DateInput(attrs={'type': 'date'}),
            'obs': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('tipo', css_class='col-md-4'),
                Column('data_transfer', css_class='col-md-4'),
                Column('data_aseita', css_class='col-md-4'),
            ),
            Row(
                Column('from_eskola', css_class='col-md-6'),
                Column('ba_eskola', css_class='col-md-6'),
            ),
            'obs',
            Submit('submit', 'Rejista Transferénsia', css_class='btn btn-primary'),
            HTML('<a href="javascript:history.back()" class="btn btn-outline-secondary ms-2">Kansela</a>'),
        )


SCHOOL_NAME = 'ES 1912 Same'


class EstudanteTransferInForm(forms.ModelForm):
    """Transfer-in form used from the Transferensia picker modal — 'ba_eskola' is always this school."""
    class Meta:
        model = EstudanteTransfer
        fields = ['from_eskola', 'data_transfer', 'data_aseita', 'obs']
        labels = {'from_eskola': 'Husi Eskola'}
        widgets = {
            'data_transfer': forms.DateInput(attrs={'type': 'date'}),
            'data_aseita': forms.DateInput(attrs={'type': 'date'}),
            'obs': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            'from_eskola',
            Row(
                Column('data_transfer', css_class='col-md-6'),
                Column('data_aseita', css_class='col-md-6'),
            ),
            'obs',
            Submit('submit', 'Rejista Transferénsia Tama'),
        )

    def save(self, commit=True):
        self.instance.tipo = 'IN'
        self.instance.ba_eskola = SCHOOL_NAME
        return super().save(commit=commit)


class EstudanteTransferOutForm(forms.ModelForm):
    """Transfer-out form used from the Transferensia picker modal — 'from_eskola' is always this school."""
    class Meta:
        model = EstudanteTransfer
        fields = ['ba_eskola', 'data_transfer', 'data_aseita', 'obs']
        labels = {'ba_eskola': 'Ba Eskola'}
        widgets = {
            'data_transfer': forms.DateInput(attrs={'type': 'date'}),
            'data_aseita': forms.DateInput(attrs={'type': 'date'}),
            'obs': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            'ba_eskola',
            Row(
                Column('data_transfer', css_class='col-md-6'),
                Column('data_aseita', css_class='col-md-6'),
            ),
            'obs',
            Submit('submit', 'Rejista Transferénsia Sai'),
        )

    def save(self, commit=True):
        self.instance.tipo = 'OUT'
        self.instance.from_eskola = SCHOOL_NAME
        return super().save(commit=commit)
