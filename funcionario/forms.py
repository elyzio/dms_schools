from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, Fieldset, Submit, HTML
from .models import Professor, ProfessorCarreira, ProfessorEstadu, ProfessorUser, ProfessorClasse, ProfessorMateria


class ProfessorForm(forms.ModelForm):
    class Meta:
        model = Professor
        fields = [
            'nome', 'sexu', 'data_moris', 'fatin_moris', 'nacionalidade',
            'eleitoral_prof', 'emis_prof',
            'distrito', 'subdistrito', 'suco', 'aldeia',
            'kontatu', 'hela_fatin', 'email',
            'nivel_akademiku', 'grau_akademiku',
            'numero_funcionario', 'data_contratacao', 'estadu_civil',
            'imagem',
        ]
        widgets = {
            'data_moris': forms.DateInput(attrs={'type': 'date'}),
            'data_contratacao': forms.DateInput(attrs={'type': 'date'}),
        }

        labels = {
            'nome': 'Naran',
            'eleitoral_prof': 'No. Eleitoral',
            'emis_prof': 'No. EMIS',
            'data_contratacao': 'Data Kontratu',
            'numero_funcionario': 'No. Funcionario',
            'nivel_akademiku': 'Nivel Akademiku',
            'grau_akademiku': 'Grau Akademiku',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        creating = self.instance.pk is None
        if creating:
            self.fields['estadu'] = forms.ChoiceField(choices=Professor.STATUS_CHOICES, label='Estatutu')
            administrativu_row = Row(
                Column('estadu', css_class='col-md-6'),
                Column('data_contratacao', css_class='col-md-6'),
            )
        else:
            administrativu_row = Row(
                Column('data_contratacao', css_class='col-md-6'),
            )

        self.helper = FormHelper()
        self.helper.layout = Layout(
            Fieldset(
                'Identidade Pessoal',
                Row(
                    Column('nome', css_class='col-md-6'),
                    Column('sexu', css_class='col-md-3'),
                    Column('estadu_civil', css_class='col-md-3'),
                ),
                Row(
                    Column('data_moris', css_class='col-md-4'),
                    Column('fatin_moris', css_class='col-md-4'),
                    Column('hela_fatin', css_class='col-md-4'),
                ),
                Row(
                    Column('nacionalidade', css_class='col-md-6'),
                    Column('eleitoral_prof', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                'Informasaun',
                Row(
                    Column('emis_prof', css_class='col-md-6'),
                    Column('numero_funcionario', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                'Kontatu',
                Row(
                    Column('kontatu', css_class='col-md-6'),
                    Column('email', css_class='col-md-6'),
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
                'Akademiku',
                Row(
                    Column('nivel_akademiku', css_class='col-md-6'),
                    Column('grau_akademiku', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                'Administrativu',
                administrativu_row,
            ),
            Fieldset(
                'Foto',
                'imagem',
            ),
            Submit('submit', 'Salva', css_class='btn btn-primary'),
            HTML('<a href="javascript:history.back()" class="btn btn-outline-secondary ms-2">Kansela</a>'),
        )

    def save(self, commit=True):
        professor = super().save(commit=False)
        if 'estadu' in self.fields:
            professor.estadu = self.cleaned_data['estadu']
        if commit:
            professor.save()
        return professor


class ProfessorCarreiraForm(forms.ModelForm):
    class Meta:
        model = ProfessorCarreira
        fields = ['grau', 'eskalaon', 'posisaun_prof', 'payroll', 'data_efetiva', 'obs']
        widgets = {
            'data_efetiva': forms.DateInput(attrs={'type': 'date'}),
            'obs': forms.Textarea(attrs={'rows': 2}),
        }
        labels = {
            'grau': 'Grau',
            'eskalaon': 'Eskalaon',
            'posisaun_prof': 'Pozisaun',
            'payroll': 'Payroll',
            'data_efetiva': 'Data Efetiva',
            'obs': 'Observasaun',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        submit_label = 'Atualiza Karera' if self.instance.pk else 'Rejista Karera'
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('grau', css_class='col-md-3'),
                Column('eskalaon', css_class='col-md-3'),
                Column('posisaun_prof', css_class='col-md-3'),
                Column('payroll', css_class='col-md-3'),
            ),
            'data_efetiva',
            'obs',
            Submit('submit', submit_label, css_class='btn btn-primary'),
            HTML('<a href="javascript:history.back()" class="btn btn-outline-secondary ms-2">Kansela</a>'),
        )


class ProfessorEstaduForm(forms.ModelForm):
    class Meta:
        model = ProfessorEstadu
        fields = ['status_emprego', 'estadu', 'data_efetiva', 'obs']
        widgets = {
            'data_efetiva': forms.DateInput(attrs={'type': 'date'}),
            'obs': forms.Textarea(attrs={'rows': 2}),
        }
        labels = {
            'status_emprego': 'Situasaun Empregu',
            'estadu': 'Estatutu',
            'data_efetiva': 'Data Efetiva',
            'obs': 'Observasaun',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        submit_label = 'Atualiza Situasaun' if self.instance.pk else 'Rejista Situasaun'
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('status_emprego', css_class='col-md-6'),
                Column('estadu', css_class='col-md-6'),
            ),
            'data_efetiva',
            'obs',
            Submit('submit', submit_label, css_class='btn btn-primary'),
            HTML('<a href="javascript:history.back()" class="btn btn-outline-secondary ms-2">Kansela</a>'),
        )


class ProfessorUserPasswordChangeForm(forms.Form):
    password1 = forms.CharField(widget=forms.PasswordInput, label='Password Foun')
    password2 = forms.CharField(widget=forms.PasswordInput, label='Konfirma Password Foun')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('password1', css_class='col-md-6'),
                Column('password2', css_class='col-md-6'),
            ),
            Submit('submit', 'Troka Password', css_class='btn btn-primary'),
            HTML('<a href="javascript:history.back()" class="btn btn-outline-secondary ms-2">Kansela</a>'),
        )

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', 'Password la hanesan.')
        return cleaned


class ProfessorSelfUpdateForm(forms.ModelForm):
    """Form for professors to update their own non-principal data."""

    _DISABLED = [
        'nome', 'emis_prof', 'numero_funcionario', 'posisaun_prof', 'estadu', 'data_contratacao',
        'grau', 'eskalaon', 'payroll',
    ]

    class Meta:
        model = Professor
        fields = [
            # disabled — shown but locked
            'nome', 'emis_prof', 'numero_funcionario', 'posisaun_prof', 'estadu', 'data_contratacao',
            'grau', 'eskalaon', 'payroll',
            # editable
            'sexu', 'estadu_civil', 'data_moris', 'fatin_moris', 'nacionalidade',
            'eleitoral_prof',
            'distrito', 'subdistrito', 'suco', 'aldeia',
            'kontatu', 'email', 'hela_fatin',
            'nivel_akademiku', 'grau_akademiku',
            'imagem',
        ]
        widgets = {
            'data_moris': forms.DateInput(attrs={'type': 'date'}),
            'data_contratacao': forms.DateInput(attrs={'type': 'date'}),
        }
        labels = {
            'nome': 'Naran',
            'emis_prof': 'No. EMIS',
            'numero_funcionario': 'No. Funcionario',
            'posisaun_prof': 'Pozisaun',
            'estadu': 'Estatutu',
            'data_contratacao': 'Data Kontratu',
            'eleitoral_prof': 'No. Eleitoral',
            'nivel_akademiku': 'Nivel Akademiku',
            'grau_akademiku': 'Grau Akademiku',
            'grau': 'Grau',
            'eskalaon': 'Eskalaon',
            'payroll': 'Payroll',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in self._DISABLED:
            if field_name in self.fields:
                self.fields[field_name].disabled = True
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Fieldset(
                'Informasaun Prinsipal',
                Row(
                    Column('nome', css_class='col-md-6'),
                    Column('emis_prof', css_class='col-md-3'),
                    Column('numero_funcionario', css_class='col-md-3'),
                ),
                Row(
                    Column('posisaun_prof', css_class='col-md-4'),
                    Column('estadu', css_class='col-md-4'),
                    Column('data_contratacao', css_class='col-md-4'),
                ),
                Row(
                    Column('grau', css_class='col-md-4'),
                    Column('eskalaon', css_class='col-md-4'),
                    Column('payroll', css_class='col-md-4'),
                ),
            ),
            Fieldset(
                'Informasaun Pessoal',
                Row(
                    Column('sexu', css_class='col-md-3'),
                    Column('estadu_civil', css_class='col-md-3'),
                    Column('data_moris', css_class='col-md-3'),
                    Column('fatin_moris', css_class='col-md-3'),
                ),
                Row(
                    Column('eleitoral_prof', css_class='col-md-6'),
                    Column('nacionalidade', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                'Enderesu & Kontatu',
                Row(
                    Column('distrito', css_class='col-md-6'),
                    Column('subdistrito', css_class='col-md-6'),
                ),
                Row(
                    Column('suco', css_class='col-md-6'),
                    Column('aldeia', css_class='col-md-6'),
                ),
                Row(
                    Column('kontatu', css_class='col-md-4'),
                    Column('email', css_class='col-md-4'),
                    Column('hela_fatin', css_class='col-md-4'),
                ),
            ),
            Fieldset(
                'Formasaun Akademiku',
                Row(
                    Column('nivel_akademiku', css_class='col-md-6'),
                    Column('grau_akademiku', css_class='col-md-6'),
                ),
            ),
            Fieldset('Foto', 'imagem'),
            Submit('submit', 'Atualiza Perfil', css_class='btn btn-primary'),
            HTML('<a href="javascript:history.back()" class="btn btn-outline-secondary ms-2">Kansela</a>'),
        )


class ProfessorMateriaForm(forms.ModelForm):
    class Meta:
        model = ProfessorMateria
        fields = ['professor', 'materia', 'classe', 'is_active']
        labels = {
            'is_active': 'Ativu',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('professor', css_class='col-md-6'),
                Column('materia', css_class='col-md-6'),
            ),
            Row(
                Column('classe', css_class='col-md-6'),
                Column('is_active', css_class='col-md-6 pt-4'),
            ),
            Submit('submit', 'Salva', css_class='btn btn-primary'),
            HTML('<a href="javascript:history.back()" class="btn btn-outline-secondary ms-2">Kansela</a>'),
        )


class ProfessorClasseForm(forms.ModelForm):
    class Meta:
        model = ProfessorClasse
        fields = ['professor', 'ano', 'departamento', 'classe', 'turma', 'is_class_teacher']
        labels = {
            'is_class_teacher': 'Profesor Prinsipal',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Row(
                Column('professor', css_class='col-md-6'),
                Column('ano', css_class='col-md-6'),
            ),
            Row(
                Column('departamento', css_class='col-md-4'),
                Column('classe', css_class='col-md-4'),
                Column('turma', css_class='col-md-4'),
            ),
            Row(
                Column('is_class_teacher', css_class='col-md-6 pt-4'),
            ),
            Submit('submit', 'Salva', css_class='btn btn-primary'),
            HTML('<a href="javascript:history.back()" class="btn btn-outline-secondary ms-2">Kansela</a>'),
        )
