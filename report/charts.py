from django.db.models import Count
from estudante.models import Estudante, EstudanteClasse, EstudanteAlumni, EstudanteTransfer
from funcionario.models import Professor, ProfessorClasse


def get_students_by_sex(ano=None):
    if ano is not None:
        student_ids = EstudanteClasse.objects.filter(
            ano=ano, estudante__is_delete=False,
        ).values_list('estudante_id', flat=True).distinct()
        qs = Estudante.objects.filter(id__in=student_ids)
    else:
        qs = Estudante.objects.filter(is_active=True, is_delete=False)
    mane = qs.filter(sexu='M').count()
    feto = qs.filter(sexu='F').count()
    return {
        'labels': ['Mane', 'Feto'],
        'data': [mane, feto],
        'colors': ['#36A2EB', '#FF6384'],
    }


def get_teachers_by_sex():
    qs = Professor.objects.filter(is_active=True, is_delete=False)
    mane = qs.filter(sexu='M').count()
    feto = qs.filter(sexu='F').count()
    return {
        'labels': ['Mane', 'Feto'],
        'data': [mane, feto],
        'colors': ['#36A2EB', '#FF6384'],
    }


def get_students_by_status():
    qs = Estudante.objects.filter(is_delete=False)
    aktivo = qs.filter(is_active=True).count()
    transfer = qs.filter(is_transfer=True).count()
    alumni = qs.filter(is_alumni=True).count()
    inativo = qs.filter(is_active=False, is_transfer=False, is_alumni=False).count()
    return {
        'labels': ['Ativo', 'Transfer', 'Alumni', 'Inativo'],
        'data': [aktivo, transfer, alumni, inativo],
        'colors': ['#4CAF50', '#FFC107', '#9C27B0', '#F44336'],
    }


def get_teachers_by_estadu():
    _labels = {
        'KONTRATADU': 'Kontratadu',
        'PERMANENTE': 'Permanente',
        'VOLUNTARIU': 'Voluntariu',
        'PARCIAL': 'Parcial',
    }
    _colors = ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0']
    qs = Professor.objects.filter(is_active=True, is_delete=False)
    data = qs.values('estadu').annotate(total=Count('id')).order_by('estadu')
    labels = [_labels.get(d['estadu'], d['estadu']) for d in data]
    counts = [d['total'] for d in data]
    return {
        'labels': labels,
        'data': counts,
        'colors': _colors[: len(labels)],
    }


def get_teachers_by_status_emprego_chart():
    _labels = dict(Professor.STATUS_EMPREGO_CHOICES)
    _colors = {'AKTIVU': '#4CAF50', 'DEMISAUN': '#F44336', 'LISENSA': '#FFC107', 'REFORMA': '#9C27B0'}
    # not filtered by is_active — that flag is derived from status_emprego, so filtering on it
    # would collapse this chart down to a single "Aktivu" bar.
    qs = Professor.objects.filter(is_delete=False)
    data = qs.values('status_emprego').annotate(total=Count('id')).order_by('status_emprego')
    labels = [_labels.get(d['status_emprego'], d['status_emprego']) for d in data]
    counts = [d['total'] for d in data]
    colors = [_colors.get(d['status_emprego'], '#C9CBCF') for d in data]
    return {
        'labels': labels,
        'data': counts,
        'colors': colors,
    }


def get_teachers_by_nivel():
    _labels = {
        'D1': 'D1', 'D2': 'D2', 'D3': 'D3',
        'S1': 'S1/Lisensiadur',
        'S2': 'S2/Masteradu',
        'S3': 'S3/Doutoramentu',
        'Outru': 'Outru',
    }
    _colors = ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40', '#C9CBCF']
    qs = Professor.objects.filter(is_active=True, is_delete=False)
    data = qs.values('nivel_akademiku').annotate(total=Count('id')).order_by('-total')
    labels = [_labels.get(d['nivel_akademiku'], d['nivel_akademiku']) for d in data]
    counts = [d['total'] for d in data]
    return {
        'labels': labels,
        'data': counts,
        'colors': _colors[: len(labels)],
    }


def get_students_by_district_chart(ano=None):
    if ano is not None:
        student_ids = EstudanteClasse.objects.filter(
            ano=ano, estudante__is_delete=False,
        ).values_list('estudante_id', flat=True).distinct()
        qs = Estudante.objects.filter(id__in=student_ids)
    else:
        qs = Estudante.objects.filter(is_active=True, is_delete=False)
    data = qs.values('distrito__distrito').annotate(total=Count('id')).order_by('-total')
    labels = [d['distrito__distrito'] or 'N/A' for d in data]
    counts = [d['total'] for d in data]
    return {'labels': labels, 'data': counts}


def get_students_by_classe_chart(ano):
    qs = EstudanteClasse.objects.filter(ano=ano, estudante__is_delete=False)
    data = qs.values('classe__classe').annotate(total=Count('estudante', distinct=True)).order_by('classe__classe')
    labels = [d['classe__classe'] for d in data]
    counts = [d['total'] for d in data]
    return {'labels': labels, 'data': counts}


def get_students_by_departamentu_chart(ano):
    qs = EstudanteClasse.objects.filter(ano=ano, estudante__is_delete=False)
    data = qs.values('departamentu__departamento').annotate(total=Count('estudante', distinct=True)).order_by('-total')
    labels = [d['departamentu__departamento'] or 'N/A' for d in data]
    counts = [d['total'] for d in data]
    return {'labels': labels, 'data': counts}


def get_alumni_by_sex_chart(ano):
    qs = Estudante.objects.filter(estudantealumni__ano=ano).distinct()
    mane = qs.filter(sexu='M').count()
    feto = qs.filter(sexu='F').count()
    return {
        'labels': ['Mane', 'Feto'],
        'data': [mane, feto],
        'colors': ['#36A2EB', '#FF6384'],
    }


def get_alumni_by_distrito_chart(ano):
    qs = Estudante.objects.filter(estudantealumni__ano=ano)
    data = qs.values('distrito__distrito').annotate(total=Count('id', distinct=True)).order_by('-total')
    labels = [d['distrito__distrito'] or 'N/A' for d in data]
    counts = [d['total'] for d in data]
    return {'labels': labels, 'data': counts}


def get_alumni_by_departamentu_chart(ano):
    qs = EstudanteAlumni.objects.filter(ano=ano)
    data = qs.values('estudante_classe__departamentu__departamento').annotate(
        total=Count('id'),
    ).order_by('-total')
    labels = [d['estudante_classe__departamentu__departamento'] or 'N/A' for d in data]
    counts = [d['total'] for d in data]
    return {'labels': labels, 'data': counts}


def get_teachers_by_distrito_chart():
    qs = Professor.objects.filter(is_active=True, is_delete=False)
    data = qs.values('distrito__distrito').annotate(total=Count('id')).order_by('-total')
    labels = [d['distrito__distrito'] or 'N/A' for d in data]
    counts = [d['total'] for d in data]
    return {'labels': labels, 'data': counts}


def get_teachers_by_departamentu_chart(ano=None):
    qs = ProfessorClasse.objects.filter(professor__is_active=True, professor__is_delete=False)
    if ano is not None:
        qs = qs.filter(ano=ano)
    else:
        qs = qs.filter(ano__is_active=True)
    data = qs.values('departamento__departamento').annotate(total=Count('professor', distinct=True)).order_by('-total')
    labels = [d['departamento__departamento'] or 'N/A' for d in data]
    counts = [d['total'] for d in data]
    return {'labels': labels, 'data': counts}


def get_teachers_by_posisaun_chart():
    _labels = {
        'DIRETOR': 'Diretor/a',
        'DIRETOR_ADJUNTO': 'Diretor Adjunto',
        'GAT': 'GAT',
        'PROFESSOR': 'Professor/a',
        'TECNICO_ADMINISTRAÇÃO': 'Tecnico Administrasaun',
        'APOIA_ADMINISTRAÇÃO': 'Apoia Administrasaun',
        'GURDA_ESCOLA': 'Guarda Eskola',
        'TECNICO_AGUA_SANEAMENTO': 'Tecnico Bee no Saneamentu',
        'JARDINHEIRA': 'Jardinheira',
    }
    _colors = ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40', '#C9CBCF', '#8BC34A', '#E91E63']
    qs = Professor.objects.filter(is_active=True, is_delete=False)
    data = qs.values('posisaun_prof').annotate(total=Count('id')).order_by('-total')
    labels = [_labels.get(d['posisaun_prof'], d['posisaun_prof'] or 'N/A') for d in data]
    counts = [d['total'] for d in data]
    return {
        'labels': labels,
        'data': counts,
        'colors': _colors[: len(labels)],
    }


def _transferensia_qs(year=None):
    qs = EstudanteTransfer.objects.all()
    if year:
        qs = qs.filter(data_transfer__year=year)
    return qs


def get_transferensia_by_tipo_chart(year=None):
    qs = _transferensia_qs(year)
    tama = qs.filter(tipo='IN').count()
    sai = qs.filter(tipo='OUT').count()
    return {
        'labels': ['Tama', 'Sai'],
        'data': [tama, sai],
        'colors': ['#36A2EB', '#FFCE56'],
    }


def get_transferensia_by_departamentu_chart(year=None):
    qs = _transferensia_qs(year).filter(estudante_classe__isnull=False)
    data = qs.values('estudante_classe__departamentu__departamento').annotate(
        total=Count('id'),
    ).order_by('-total')
    labels = [d['estudante_classe__departamentu__departamento'] or 'N/A' for d in data]
    counts = [d['total'] for d in data]
    return {'labels': labels, 'data': counts}


def get_transferensia_by_distrito_chart(year=None):
    qs = _transferensia_qs(year)
    data = qs.values('estudante__distrito__distrito').annotate(total=Count('id')).order_by('-total')
    labels = [d['estudante__distrito__distrito'] or 'N/A' for d in data]
    counts = [d['total'] for d in data]
    return {'labels': labels, 'data': counts}
