import json
from django.shortcuts import render, get_object_or_404
from django.db.models import Prefetch, Count
from main.mixins import not_teacher_required

from estudante.models import Estudante, EstudanteClasse, EstudanteAlumni, EstudanteTransfer
from funcionario.models import Professor, ProfessorMateria
from custom.models import Ano, Distrito, Classe, Turma, Departamento, Materia

from .charts import (
    get_students_by_sex,
    get_teachers_by_sex,
    get_students_by_status,
    get_teachers_by_estadu,
    get_teachers_by_nivel,
    get_students_by_district_chart,
    get_students_by_classe_chart,
    get_students_by_departamentu_chart,
    get_alumni_by_sex_chart,
    get_alumni_by_distrito_chart,
    get_alumni_by_departamentu_chart,
    get_teachers_by_distrito_chart,
    get_teachers_by_departamentu_chart,
    get_teachers_by_posisaun_chart,
    get_teachers_by_status_emprego_chart,
    get_transferensia_by_tipo_chart,
    get_transferensia_by_departamentu_chart,
    get_transferensia_by_distrito_chart,
)
from .tables import (
    get_students_by_district_table,
    get_students_by_classe_turma_table,
    get_teachers_by_posisaun_table,
    get_teachers_by_estadu_table,
    get_students_count_by_year_table,
    get_alumni_by_year_table,
)


@not_teacher_required
def grafiku_view(request):
    context = {
        'students_by_sex': json.dumps(get_students_by_sex()),
        'teachers_by_sex': json.dumps(get_teachers_by_sex()),
        'students_by_status': json.dumps(get_students_by_status()),
        'teachers_by_estadu': json.dumps(get_teachers_by_estadu()),
        'teachers_by_nivel': json.dumps(get_teachers_by_nivel()),
        'students_by_district': json.dumps(get_students_by_district_chart()),
    }
    return render(request, 'report/grafiku.html', context)


@not_teacher_required
def tabela_view(request):
    district_table = get_students_by_district_table()
    district_total = sum(d['total'] for d in district_table)
    teachers_estadu, teachers_total = get_teachers_by_estadu_table()
    context = {
        'students_by_district': district_table,
        'district_total': district_total,
        'students_by_classe_turma': get_students_by_classe_turma_table(),
        'teachers_by_posisaun': get_teachers_by_posisaun_table(),
        'teachers_by_estadu': teachers_estadu,
        'teachers_total': teachers_total,
    }
    return render(request, 'report/tabela.html', context)


def _get_active_enrollment_prefetch():
    try:
        ano_aktivo = Ano.objects.get(is_active=True)
        qs = EstudanteClasse.objects.filter(ano=ano_aktivo).select_related('classe', 'turma', 'departamentu')
        return ano_aktivo, qs
    except Ano.DoesNotExist:
        return None, EstudanteClasse.objects.none()


@not_teacher_required
def report_estudante_list_view(request):
    qs = Estudante.objects.filter(is_active=True, is_delete=False).select_related('distrito')

    distrito = request.GET.get('distrito', '').strip()
    sexu = request.GET.get('sexu', '').strip()
    classe = request.GET.get('classe', '').strip()
    turma = request.GET.get('turma', '').strip()

    if distrito:
        qs = qs.filter(distrito_id=distrito)
    if sexu:
        qs = qs.filter(sexu=sexu)

    matrikula_lookup = {}
    if classe:
        matrikula_lookup['estudanteclasse__classe_id'] = classe
    if turma:
        matrikula_lookup['estudanteclasse__turma_id'] = turma
    if matrikula_lookup:
        qs = qs.filter(**matrikula_lookup)

    ano_aktivo, enrollment_qs = _get_active_enrollment_prefetch()
    qs = qs.prefetch_related(
        Prefetch('estudanteclasse_set', queryset=enrollment_qs, to_attr='current_enrollment')
    ).distinct()

    context = {
        'estudantes': qs,
        'distrito_list': Distrito.objects.all(),
        'classe_list': Classe.objects.all(),
        'turma_list': Turma.objects.all(),
        'distrito_filter': distrito,
        'sexu_filter': sexu,
        'classe_filter': classe,
        'turma_filter': turma,
        'ano_aktivo': ano_aktivo,
        'has_filters': any([distrito, sexu, classe, turma]),
    }
    return render(request, 'report/estudante/estudante_list.html', context)


@not_teacher_required
def report_professor_list_view(request):
    qs = Professor.objects.filter(is_active=True, is_delete=False).select_related('distrito')

    sexu = request.GET.get('sexu', '').strip()
    estadu = request.GET.get('estadu', '').strip()
    posisaun = request.GET.get('posisaun', '').strip()
    nivel = request.GET.get('nivel', '').strip()

    if sexu:
        qs = qs.filter(sexu=sexu)
    if estadu:
        qs = qs.filter(estadu=estadu)
    if posisaun:
        qs = qs.filter(posisaun_prof=posisaun)
    if nivel:
        qs = qs.filter(nivel_akademiku=nivel)

    context = {
        'professores': qs,
        'status_choices': Professor.STATUS_CHOICES,
        'nivel_choices': Professor.NIVEL_AKADEMIK,
        'posisaun_choices': Professor.POSISAUN,
        'sexu_filter': sexu,
        'estadu_filter': estadu,
        'posisaun_filter': posisaun,
        'nivel_filter': nivel,
        'has_filters': any([sexu, estadu, posisaun, nivel]),
    }
    return render(request, 'report/professor/professor_list.html', context)


# =============================================================================
# ESTUDANTE ATIVU — year-scoped table + chart, and multi-year trend
# =============================================================================

@not_teacher_required
def report_estudante_active_table_view(request):
    ano_id = request.GET.get('ano', '').strip()
    if ano_id:
        selected_ano = Ano.objects.filter(id=ano_id).first()
    else:
        selected_ano = Ano.objects.filter(is_active=True).first()

    qs = EstudanteClasse.objects.filter(estudante__is_delete=False)
    if selected_ano:
        qs = qs.filter(ano=selected_ano)
    else:
        qs = qs.none()

    distrito = request.GET.get('distrito', '').strip()
    departamentu = request.GET.get('departamentu', '').strip()
    classe = request.GET.get('classe', '').strip()
    turma = request.GET.get('turma', '').strip()

    if distrito:
        qs = qs.filter(estudante__distrito_id=distrito)
    if departamentu:
        qs = qs.filter(departamentu_id=departamentu)
    if classe:
        qs = qs.filter(classe_id=classe)
    if turma:
        qs = qs.filter(turma_id=turma)

    qs = qs.select_related(
        'estudante', 'estudante__distrito', 'classe', 'turma', 'departamentu',
    ).order_by('classe__classe', 'turma__turma', 'estudante__nome')

    context = {
        'enrollments': qs,
        'ano_list': Ano.objects.order_by('-ano'),
        'selected_ano': selected_ano,
        'distrito_list': Distrito.objects.all(),
        'departamentu_list': Departamento.objects.all(),
        'classe_list': Classe.objects.all(),
        'turma_list': Turma.objects.all(),
        'distrito_filter': distrito,
        'departamentu_filter': departamentu,
        'classe_filter': classe,
        'turma_filter': turma,
        'has_filters': any([distrito, departamentu, classe, turma]),
    }
    return render(request, 'report/estudante/estudante_active_table.html', context)


@not_teacher_required
def report_estudante_active_chart_view(request):
    ano_id = request.GET.get('ano', '').strip()
    if ano_id:
        selected_ano = Ano.objects.filter(id=ano_id).first()
    else:
        selected_ano = Ano.objects.filter(is_active=True).first()

    empty = {'labels': [], 'data': []}
    context = {
        'ano_list': Ano.objects.order_by('-ano'),
        'selected_ano': selected_ano,
        'students_by_sex': json.dumps(get_students_by_sex(selected_ano) if selected_ano else empty),
        'students_by_district': json.dumps(get_students_by_district_chart(selected_ano) if selected_ano else empty),
        'students_by_classe': json.dumps(get_students_by_classe_chart(selected_ano) if selected_ano else empty),
        'students_by_departamentu': json.dumps(get_students_by_departamentu_chart(selected_ano) if selected_ano else empty),
    }
    return render(request, 'report/estudante/estudante_active_chart.html', context)


@not_teacher_required
def report_estudante_trend_view(request):
    data = get_students_count_by_year_table()
    all_rows = data['rows']
    departamentos = data['departamentos']

    ano_list = Ano.objects.order_by('ano')

    start_id = request.GET.get('start', '').strip()
    end_id = request.GET.get('end', '').strip()

    start_ano = ano_list.filter(id=start_id).first() if start_id else ano_list.first()
    end_ano = ano_list.filter(id=end_id).first() if end_id else Ano.objects.filter(is_active=True).first()

    rows = all_rows
    if start_ano:
        rows = [r for r in rows if r['ano'] >= start_ano.ano]
    if end_ano:
        rows = [r for r in rows if r['ano'] <= end_ano.ano]

    context = {
        'departamentos': departamentos,
        'rows': rows,
        'ano_list': ano_list,
        'start_ano': start_ano,
        'end_ano': end_ano,
        'has_filters': bool(start_id or end_id),
        'trend_chart': json.dumps({
            'labels': [str(r['ano']) for r in rows],
            'total': [r['total'] for r in rows],
            'departamentos': [
                {
                    'sigla': dep.sigla or dep.departamento,
                    'data': [row['deps'][idx]['total'] for row in rows],
                }
                for idx, dep in enumerate(departamentos)
            ],
        }),
    }
    return render(request, 'report/estudante/estudante_trend.html', context)


# =============================================================================
# ALUMNI — year summary, per-year department-grouped detail, and chart
# =============================================================================

@not_teacher_required
def report_alumni_years_view(request):
    context = get_alumni_by_year_table()
    return render(request, 'report/alumni/alumni_years.html', context)


@not_teacher_required
def report_alumni_year_detail_view(request, ano_id):
    ano = get_object_or_404(Ano, pk=ano_id)
    alumni_qs = (
        EstudanteAlumni.objects.filter(ano=ano)
        .select_related('estudante', 'estudante__distrito', 'estudante_classe__departamentu')
        .order_by('estudante__nome')
    )

    departamentu_filter = request.GET.get('departamentu', '').strip()
    departamentu_obj = None
    if departamentu_filter:
        alumni_qs = alumni_qs.filter(estudante_classe__departamentu_id=departamentu_filter)
        departamentu_obj = get_object_or_404(Departamento, pk=departamentu_filter)

    alumni = list(alumni_qs)

    context = {
        'ano': ano,
        'alumni': alumni,
        'total': len(alumni),
        'departamentu_obj': departamentu_obj,
    }
    return render(request, 'report/alumni/alumni_year_detail.html', context)


@not_teacher_required
def report_alumni_chart_view(request):
    ano_id = request.GET.get('ano', '').strip()
    ano_list = Ano.objects.filter(estudantealumni__isnull=False).distinct().order_by('-ano')
    if ano_id:
        selected_ano = ano_list.filter(id=ano_id).first()
    else:
        selected_ano = ano_list.first()

    empty = {'labels': [], 'data': []}
    context = {
        'ano_list': ano_list,
        'selected_ano': selected_ano,
        'alumni_by_sex': json.dumps(get_alumni_by_sex_chart(selected_ano) if selected_ano else empty),
        'alumni_by_distrito': json.dumps(get_alumni_by_distrito_chart(selected_ano) if selected_ano else empty),
        'alumni_by_departamentu': json.dumps(get_alumni_by_departamentu_chart(selected_ano) if selected_ano else empty),
    }
    return render(request, 'report/alumni/alumni_chart.html', context)


# =============================================================================
# TEACHER — table + chart
# =============================================================================

@not_teacher_required
def report_teacher_table_view(request):
    qs = Professor.objects.filter(is_delete=False).select_related('distrito')

    distrito = request.GET.get('distrito', '').strip()
    posisaun = request.GET.get('posisaun', '').strip()
    klase = request.GET.get('klase', '').strip()
    materia = request.GET.get('materia', '').strip()
    status_emprego = request.GET.get('status_emprego', '').strip()

    if status_emprego:
        # an explicit status choice (including Lisensa/Demisaun/Reforma) replaces the
        # "active only" default, since is_active is itself derived from status_emprego.
        qs = qs.filter(status_emprego=status_emprego)
    else:
        qs = qs.filter(is_active=True)

    if distrito:
        qs = qs.filter(distrito_id=distrito)
    if posisaun:
        qs = qs.filter(posisaun_prof=posisaun)
    if klase or materia:
        pm_qs = ProfessorMateria.objects.filter(is_active=True)
        if klase:
            pm_qs = pm_qs.filter(classe_id=klase)
        if materia:
            pm_qs = pm_qs.filter(materia_id=materia)
        qs = qs.filter(id__in=pm_qs.values_list('professor_id', flat=True))

    qs = qs.distinct().order_by('nome')

    context = {
        'professores': qs,
        'distrito_list': Distrito.objects.all(),
        'posisaun_choices': Professor.POSISAUN,
        'classe_list': Classe.objects.all(),
        'materia_list': Materia.objects.order_by('materia'),
        'status_emprego_choices': Professor.STATUS_EMPREGO_CHOICES,
        'distrito_filter': distrito,
        'posisaun_filter': posisaun,
        'klase_filter': klase,
        'materia_filter': materia,
        'status_emprego_filter': status_emprego,
        'has_filters': any([distrito, posisaun, klase, materia, status_emprego]),
    }
    return render(request, 'report/professor/professor_table.html', context)


@not_teacher_required
def report_teacher_chart_view(request):
    context = {
        'teachers_by_sex': json.dumps(get_teachers_by_sex()),
        'teachers_by_distrito': json.dumps(get_teachers_by_distrito_chart()),
        'teachers_by_posisaun': json.dumps(get_teachers_by_posisaun_chart()),
        'teachers_by_estadu': json.dumps(get_teachers_by_estadu()),
        'teachers_by_status_emprego': json.dumps(get_teachers_by_status_emprego_chart()),
        'teachers_by_nivel': json.dumps(get_teachers_by_nivel()),
        'teachers_by_departamentu': json.dumps(get_teachers_by_departamentu_chart()),
    }
    return render(request, 'report/professor/professor_chart.html', context)


@not_teacher_required
def report_teacher_grau_eskalaon_view(request):
    counts = {
        (d['grau'], d['eskalaon']): d['total']
        for d in Professor.objects.filter(
            is_active=True, is_delete=False, grau__isnull=False, eskalaon__isnull=False,
        ).values('grau', 'eskalaon').annotate(total=Count('id'))
    }

    rows = []
    for grau_val, grau_label in Professor.GRAU_CHOICES:
        cells = [
            {'eskalaon': eskalaon_val, 'total': counts.get((grau_val, eskalaon_val), 0)}
            for eskalaon_val, _ in Professor.ESKALAON_CHOICES
        ]
        rows.append({'grau': grau_val, 'grau_label': grau_label, 'cells': cells})

    eskalaon_totals = [
        sum(row['cells'][i]['total'] for row in rows)
        for i in range(len(Professor.ESKALAON_CHOICES))
    ]
    grand_total = sum(eskalaon_totals)

    context = {
        'rows': rows,
        'eskalaon_choices': Professor.ESKALAON_CHOICES,
        'eskalaon_totals': eskalaon_totals,
        'grand_total': grand_total,
    }
    return render(request, 'report/professor/professor_grau_eskalaon.html', context)


@not_teacher_required
def report_teacher_grau_eskalaon_detail_view(request, grau, eskalaon):
    professores = Professor.objects.filter(
        is_active=True, is_delete=False, grau=grau, eskalaon=eskalaon,
    ).select_related('distrito').order_by('nome')

    context = {
        'professores': professores,
        'grau': grau,
        'eskalaon': eskalaon,
        'grau_label': dict(Professor.GRAU_CHOICES).get(grau, grau),
        'eskalaon_label': dict(Professor.ESKALAON_CHOICES).get(eskalaon, eskalaon),
    }
    return render(request, 'report/professor/professor_grau_eskalaon_detail.html', context)


# =============================================================================
# TRANSFERENSIA — table + chart
# =============================================================================

def _transferensia_years():
    return list(
        EstudanteTransfer.objects.exclude(data_transfer__isnull=True)
        .dates('data_transfer', 'year')
    )


@not_teacher_required
def report_transferensia_table_view(request):
    qs = EstudanteTransfer.objects.select_related(
        'estudante', 'estudante__distrito', 'estudante_classe__departamentu', 'estudante_classe__classe',
    )

    year = request.GET.get('year', '').strip()
    if year:
        qs = qs.filter(data_transfer__year=year)

    tipo = request.GET.get('tipo', '').strip()
    if tipo in ('IN', 'OUT'):
        qs = qs.filter(tipo=tipo)

    departamentu = request.GET.get('departamentu', '').strip()
    if departamentu:
        qs = qs.filter(estudante_classe__departamentu_id=departamentu)

    classe = request.GET.get('classe', '').strip()
    if classe:
        qs = qs.filter(estudante_classe__classe_id=classe)

    context = {
        'transfers': qs.order_by('-data_transfer'),
        'years': [d.year for d in _transferensia_years()],
        'year_filter': year,
        'tipo_filter': tipo,
        'departamentu_filter': departamentu,
        'classe_filter': classe,
        'departamentu_list': Departamento.objects.all(),
        'classe_list': Classe.objects.all(),
        'has_filters': any([year, tipo, departamentu, classe]),
    }
    return render(request, 'report/transferensia/transferensia_table.html', context)


@not_teacher_required
def report_transferensia_chart_view(request):
    year = request.GET.get('year', '').strip()
    year_int = int(year) if year else None

    context = {
        'years': [d.year for d in _transferensia_years()],
        'year_filter': year,
        'transferensia_by_tipo': json.dumps(get_transferensia_by_tipo_chart(year_int)),
        'transferensia_by_departamentu': json.dumps(get_transferensia_by_departamentu_chart(year_int)),
        'transferensia_by_distrito': json.dumps(get_transferensia_by_distrito_chart(year_int)),
    }
    return render(request, 'report/transferensia/transferensia_chart.html', context)
