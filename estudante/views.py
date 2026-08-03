from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Prefetch, Exists, OuterRef
from django.urls import reverse
from django.utils import timezone
from custom.models import Departamento, Classe, Turma, Distrito, Ano
from main.mixins import admin_required, not_teacher_required, teacher_required
from funcionario.models import ProfessorClasse
from .models import Estudante, EstudanteClasse, EstudanteTransfer, EstudanteAlumni
from .forms import (
    EstudanteForm, EstudanteClasseForm, EstudanteTransferForm,
    EstudanteTransferInForm, EstudanteTransferOutForm, ReinskrisaunBulkTurmaForm,
)
from .utils import build_estudante_timeline
# disabled: horariu/valor removal
# from valor.services import valor_completion_status


@not_teacher_required
def estudante_list_view(request):
    qs = Estudante.objects.filter(is_delete=False, is_active=True)
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(nome__icontains=q) | Q(emis__icontains=q))

    # Matrikula filter scoped to the active academic year only
    matrikula = request.GET.get('matrikula', '').strip()
    if matrikula == 'yes':
        qs = qs.filter(estudanteclasse__ano__is_active=True)
    elif matrikula == 'no':
        qs = qs.exclude(estudanteclasse__ano__is_active=True)

    # Departamento/classe/turma filters all scoped to the active year (one join)
    matrikula_lookup = {}
    departamentu = request.GET.get('departamentu', '').strip()
    if departamentu:
        matrikula_lookup['estudanteclasse__departamentu_id'] = departamentu
    classe = request.GET.get('classe', '').strip()
    if classe:
        matrikula_lookup['estudanteclasse__classe_id'] = classe
    turma = request.GET.get('turma', '').strip()
    if turma:
        matrikula_lookup['estudanteclasse__turma_id'] = turma
    if matrikula_lookup:
        matrikula_lookup['estudanteclasse__ano__is_active'] = True
        qs = qs.filter(**matrikula_lookup)

    distrito = request.GET.get('distrito', '').strip()
    if distrito:
        qs = qs.filter(distrito_id=distrito)

    # Attach each student's current-year enrollment as a single-item list
    current_year_prefetch = Prefetch(
        'estudanteclasse_set',
        queryset=EstudanteClasse.objects.filter(
            ano__is_active=True
        ).select_related('departamentu', 'classe', 'turma'),
        to_attr='current_matricula',
    )
    qs = qs.prefetch_related(current_year_prefetch)

    estudantes = list(qs.distinct())
    # disabled: horariu/valor removal (promotion is now unconditional, see estudante_passa_view)
    # for estudante in estudantes:
    #     for cm in estudante.current_matricula:
    #         cm.valor_status = valor_completion_status(cm)

    return render(request, 'estudante/estudante/list.html', {
        'estudantes': estudantes,
        'q': q,
        'matrikula': matrikula,
        'departamentu_filter': departamentu,
        'classe_filter': classe,
        'turma_filter': turma,
        'distrito_filter': distrito,
        'departamentu_list': Departamento.objects.all(),
        'classe_list': Classe.objects.all(),
        'turma_list': Turma.objects.all(),
        'distrito_list': Distrito.objects.all(),
        'has_filters': any([q, matrikula, departamentu, classe, turma, distrito]),
    })


@not_teacher_required
def estudante_detail_view(request, pk):
    estudante = get_object_or_404(Estudante, pk=pk)
    ec_base = estudante.estudanteclasse_set.select_related('ano', 'departamentu', 'classe', 'turma')
    return render(request, 'estudante/estudante/detail.html', {
        'estudante': estudante,
        'active_ano': Ano.objects.filter(is_active=True).first(),
        'current_matricula': ec_base.filter(ano__is_active=True).first(),
        'transfers': estudante.estudantetransfer_set.select_related(
            'estudante_classe__classe', 'estudante_classe__departamentu',
        ).order_by('-data_transfer'),
        'alumni_record': estudante.estudantealumni_set.select_related(
            'ano', 'estudante_classe__departamentu',
        ).first(),
        'pending_in_transfer': estudante.estudantetransfer_set.filter(
            tipo='IN', estudante_classe__isnull=True,
        ).order_by('-data_transfer').first(),
    })


@not_teacher_required
def estudante_history_view(request, pk):
    estudante = get_object_or_404(Estudante, pk=pk)
    return render(request, 'estudante/estudante/history.html', {
        'estudante': estudante,
        'timeline': build_estudante_timeline(estudante),
    })


@not_teacher_required
def estudante_matricula_history_view(request, pk):
    estudante = get_object_or_404(Estudante, pk=pk)
    ec_base = estudante.estudanteclasse_set.select_related('ano', 'departamentu', 'classe', 'turma')
    return render(request, 'estudante/estudante/matricula_history.html', {
        'estudante': estudante,
        'classes': ec_base.order_by('-ano__ano'),
    })


@admin_required
def estudante_create_view(request):
    if request.method == 'POST':
        form = EstudanteForm(request.POST, request.FILES)
        if form.is_valid():
            estudante = form.save()
            messages.success(request, f'Estudante {estudante.nome} rejistadu ho susesu.')
            return redirect('estudante-detail', pk=estudante.pk)
    else:
        form = EstudanteForm()
    return render(request, 'estudante/estudante/form.html', {'form': form, 'object': None})


@admin_required
def estudante_update_view(request, pk):
    estudante = get_object_or_404(Estudante, pk=pk)
    if request.method == 'POST':
        form = EstudanteForm(request.POST, request.FILES, instance=estudante)
        if form.is_valid():
            estudante = form.save()
            messages.success(request, f'Dados {estudante.nome} atualiza ho susesu.')
            return redirect('estudante-detail', pk=estudante.pk)
    else:
        form = EstudanteForm(instance=estudante)
    return render(request, 'estudante/estudante/form.html', {'form': form, 'object': estudante})


@admin_required
def estudante_delete_view(request, pk):
    estudante = get_object_or_404(Estudante, pk=pk)
    if request.method == 'POST':
        estudante.is_delete = True
        estudante.is_active = False
        estudante.save()
        messages.warning(request, f'Estudante {estudante.nome} hamoos ona husi sistema.')
        return redirect('estudante-list')
    return redirect('estudante-detail', pk=pk)


@admin_required
def estudante_matricula_create_view(request, pk):
    estudante = get_object_or_404(Estudante, pk=pk)
    active_ano = Ano.objects.filter(is_active=True).first()
    if not active_ano:
        messages.error(request, "Seidauk iha tinan letivu aktivu. Config tinan aktivu uluk molok rejista matrikula.")
        return redirect('estudante-detail', pk=pk)
    if active_ano.is_end:
        messages.error(request, f"Tinan letivu {active_ano.ano} ona remata. Labele rejista matrikula foun ba tinan ne'e.")
        return redirect('estudante-detail', pk=pk)
    if request.method == 'POST':
        form = EstudanteClasseForm(request.POST)
        if form.is_valid():
            form.instance.estudante = estudante
            form.save()
            # Last-resort safety net: backfill any pre-existing null IN-transfer FK
            # for this student (the normal path now redirects straight here from
            # estudante_transfer_create_view, but this catches older/skipped cases).
            EstudanteTransfer.objects.filter(
                estudante=estudante, estudante_classe__isnull=True,
            ).update(estudante_classe=form.instance)
            messages.success(request, 'Matrikula rejistadu ho susesu.')
            return redirect('estudante-detail', pk=pk)
    else:
        initial = {
            k: v for k, v in request.GET.items()
            if k in ('classe', 'departamentu', 'turma', 'data_enrollment', 'is_mid_year_transfer') and v
        }
        form = EstudanteClasseForm(initial=initial)
    return render(request, 'estudante/estudanteClasse/form.html', {'form': form, 'estudante': estudante})


# =============================================================================
# BULK MATRICULA (brand-new students — free list + mandatory confirm step)
# =============================================================================

@admin_required
def estudante_matricula_candidates_view(request):
    active_ano = Ano.objects.filter(is_active=True).first()
    # Genuinely new students only — zero EstudanteClasse rows in any year.
    # Anyone with prior enrollment history (even from an old, non-active year)
    # belongs in Reinskrisaun instead, which knows their actual origin classe;
    # this list must never offer them a free-choice class/turma form.
    qs = Estudante.objects.filter(is_active=True, is_delete=False, estudanteclasse__isnull=True)

    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(nome__icontains=q) | Q(emis__icontains=q))
    distrito = request.GET.get('distrito', '').strip()
    if distrito:
        qs = qs.filter(distrito_id=distrito)

    return render(request, 'estudante/estudanteMatricula/candidates.html', {
        'estudantes': qs.distinct().order_by('nome'),
        'form': EstudanteClasseForm(),
        'active_ano': active_ano,
        'q': q,
        'distrito_filter': distrito,
        'distrito_list': Distrito.objects.all(),
        'has_filters': any([q, distrito]),
    })


@admin_required
def estudante_matricula_bulk_review_view(request):
    if request.method != 'POST':
        return redirect('estudante-matricula-candidates')

    active_ano = Ano.objects.filter(is_active=True).first()
    if active_ano and active_ano.is_end:
        messages.error(request, f"Tinan letivu {active_ano.ano} ona remata. Labele rejista matrikula foun ba tinan ne'e.")
        return redirect('estudante-matricula-candidates')

    estudante_ids = request.POST.getlist('estudante_ids')
    form = EstudanteClasseForm(request.POST)

    if not estudante_ids:
        messages.warning(request, "Seidauk hili estudante ida.")
        return redirect('estudante-matricula-candidates')

    if not form.is_valid():
        messages.error(request, "Formuláriu la valida — favor korije.")
        return render(request, 'estudante/estudanteMatricula/candidates.html', {
            'estudantes': Estudante.objects.filter(pk__in=estudante_ids),
            'form': form,
            'reselect_ids': set(estudante_ids),
            'active_ano': Ano.objects.filter(is_active=True).first(),
            'distrito_list': Distrito.objects.all(),
        })

    selected = Estudante.objects.filter(
        pk__in=estudante_ids, is_active=True, is_delete=False,
    ).exclude(estudanteclasse__ano=form.cleaned_data['ano']).order_by('nome')

    return render(request, 'estudante/estudanteMatricula/confirm.html', {
        'estudantes': selected,
        'cleaned': form.cleaned_data,
        'post_data': request.POST,
    })


@admin_required
def estudante_matricula_bulk_commit_view(request):
    if request.method != 'POST':
        return redirect('estudante-matricula-candidates')

    active_ano = Ano.objects.filter(is_active=True).first()
    if active_ano and active_ano.is_end:
        messages.error(request, f"Tinan letivu {active_ano.ano} ona remata. Labele rejista matrikula foun ba tinan ne'e.")
        return redirect('estudante-matricula-candidates')

    estudante_ids = request.POST.getlist('estudante_ids')
    form = EstudanteClasseForm(request.POST)
    if not estudante_ids or not form.is_valid():
        messages.error(request, "Dadus la kompletu — favor hahu fila fali.")
        return redirect('estudante-matricula-candidates')

    active_ano = form.cleaned_data['ano']
    eligible = Estudante.objects.filter(
        pk__in=estudante_ids, is_active=True, is_delete=False,
    ).exclude(estudanteclasse__ano=active_ano)

    success = 0
    with transaction.atomic():
        for est in eligible:
            ec, created = EstudanteClasse.objects.get_or_create(
                estudante=est, ano=active_ano,
                classe=form.cleaned_data['classe'], turma=form.cleaned_data['turma'],
                defaults={
                    'departamentu': form.cleaned_data['departamentu'],
                    'data_enrollment': form.cleaned_data['data_enrollment'],
                    'is_mid_year_transfer': form.cleaned_data['is_mid_year_transfer'],
                },
            )
            if created:
                EstudanteTransfer.objects.filter(
                    estudante=est, estudante_classe__isnull=True,
                ).update(estudante_classe=ec)
                success += 1

    skipped = len(estudante_ids) - success
    if success:
        messages.success(request, f"{success} estudante hetan matrikula foun ho susesu.")
    if skipped:
        messages.warning(request, f"{skipped} estudante la valida ona (matrikula ona iha entretantu).")
    return redirect('estudante-matricula-candidates')


@admin_required
def estudante_transfer_create_view(request, pk):
    estudante = get_object_or_404(Estudante, pk=pk)
    active_ano = Ano.objects.filter(is_active=True).first()
    if not active_ano:
        messages.error(request, "Seidauk iha tinan letivu aktivu. Config tinan aktivu uluk molok rejista transferénsia.")
        return redirect('estudante-detail', pk=pk)
    if active_ano.is_end:
        messages.error(request, f"Tinan letivu {active_ano.ano} ona remata. Labele rejista transferénsia foun ba tinan ne'e.")
        return redirect('estudante-detail', pk=pk)
    tipo_param = request.GET.get('tipo', '').strip()
    form_class = {'IN': EstudanteTransferInForm, 'OUT': EstudanteTransferOutForm}.get(tipo_param, EstudanteTransferForm)
    if request.method == 'POST':
        form = form_class(request.POST)
        if form.is_valid():
            form.instance.estudante = estudante
            form.instance.estudante_classe = estudante.estudanteclasse_set.filter(
                ano__is_active=True,
            ).order_by('-data_enrollment').first()
            form.save()
            estudante.is_transfer = True
            if form.instance.tipo == 'OUT':
                estudante.is_active = False
            estudante.save(update_fields=['is_transfer', 'is_active'])
            messages.success(request, 'Transferénsia rejistadu ho susesu.')
            if form.instance.tipo == 'IN' and form.instance.estudante_classe_id is None:
                messages.info(request, f"Kompleta matrikula ba {estudante.nome} atu remata transferénsia tama.")
                prefill_date = form.instance.data_aseita or form.instance.data_transfer
                matricula_url = reverse('estudante-matricula', args=[pk])
                return redirect(
                    f"{matricula_url}?is_mid_year_transfer=1&data_enrollment={prefill_date:%Y-%m-%d}"
                )
            return redirect('estudante-detail', pk=pk)
    else:
        initial = {
            k: v for k, v in request.GET.items()
            if k in ('tipo',) and v
        }
        form = form_class(initial=initial)
    return render(request, 'estudante/estudanteTransfer/form.html', {'form': form, 'estudante': estudante})


@not_teacher_required
def estudante_transferensia_list_view(request):
    qs = EstudanteTransfer.objects.select_related(
        'estudante', 'estudante_classe__departamentu', 'estudante_classe__classe',
    )

    tipo = request.GET.get('tipo', '').strip()
    if tipo in ('IN', 'OUT'):
        qs = qs.filter(tipo=tipo)

    departamentu = request.GET.get('departamentu', '').strip()
    if departamentu:
        qs = qs.filter(estudante_classe__departamentu_id=departamentu)

    classe = request.GET.get('classe', '').strip()
    if classe:
        qs = qs.filter(estudante_classe__classe_id=classe)

    ano = request.GET.get('ano', '').strip()
    if ano:
        qs = qs.filter(estudante_classe__ano_id=ano)

    transfers = qs.order_by('-data_transfer')

    return render(request, 'estudante/estudanteTransfer/list.html', {
        'transfers': transfers,
        'tipo_filter': tipo,
        'departamentu_filter': departamentu,
        'classe_filter': classe,
        'ano_filter': ano,
        'departamentu_list': Departamento.objects.all(),
        'classe_list': Classe.objects.all(),
        'ano_list': Ano.objects.order_by('-ano'),
        'active_ano': Ano.objects.filter(is_active=True).first(),
        'has_filters': any([tipo, departamentu, classe, ano]),
    })


@not_teacher_required
def estudante_transferensia_picker_view(request):
    """Pick a student to start a new transfer for — same filters as the main Estudante list."""
    qs = Estudante.objects.filter(is_delete=False, is_active=True)
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(nome__icontains=q) | Q(emis__icontains=q))

    matrikula_lookup = {}
    departamentu = request.GET.get('departamentu', '').strip()
    if departamentu:
        matrikula_lookup['estudanteclasse__departamentu_id'] = departamentu
    classe = request.GET.get('classe', '').strip()
    if classe:
        matrikula_lookup['estudanteclasse__classe_id'] = classe
    turma = request.GET.get('turma', '').strip()
    if turma:
        matrikula_lookup['estudanteclasse__turma_id'] = turma
    if matrikula_lookup:
        matrikula_lookup['estudanteclasse__ano__is_active'] = True
        qs = qs.filter(**matrikula_lookup)

    distrito = request.GET.get('distrito', '').strip()
    if distrito:
        qs = qs.filter(distrito_id=distrito)

    current_year_prefetch = Prefetch(
        'estudanteclasse_set',
        queryset=EstudanteClasse.objects.filter(
            ano__is_active=True
        ).select_related('departamentu', 'classe', 'turma'),
        to_attr='current_matricula',
    )
    qs = qs.prefetch_related(current_year_prefetch)
    qs = qs.annotate(
        has_transfer_in=Exists(EstudanteTransfer.objects.filter(estudante=OuterRef('pk'), tipo='IN')),
        has_any_matricula=Exists(EstudanteClasse.objects.filter(estudante=OuterRef('pk'))),
    )

    return render(request, 'estudante/estudanteTransfer/picker.html', {
        'estudantes': list(qs.distinct()),
        'q': q,
        'departamentu_filter': departamentu,
        'classe_filter': classe,
        'turma_filter': turma,
        'distrito_filter': distrito,
        'departamentu_list': Departamento.objects.all(),
        'classe_list': Classe.objects.all(),
        'turma_list': Turma.objects.all(),
        'distrito_list': Distrito.objects.all(),
        'active_ano': Ano.objects.filter(is_active=True).first(),
        'has_filters': any([q, departamentu, classe, turma, distrito]),
        'transfer_in_form': EstudanteTransferInForm(),
        'transfer_out_form': EstudanteTransferOutForm(),
    })


# =============================================================================
# ESTUDANTE PASSA (Promotion)
# =============================================================================

@admin_required
def estudante_passa_view(request, pk):
    estudante = get_object_or_404(Estudante, pk=pk)
    if request.method == 'POST':
        cm = estudante.estudanteclasse_set.filter(ano__is_active=True).first()
        if cm:
            # disabled: horariu/valor removal (promotion is now unconditional)
            # status = valor_completion_status(cm)
            # if not status['complete']:
            #     messages.error(
            #         request,
            #         f"{estudante.nome} seidauk kompleta valor husi hotu-hotu periodo/materia "
            #         f"({status['filled']}/{status['required']}).",
            #     )
            # else:
            cm.is_passa = True
            cm.save(update_fields=['is_passa'])
            messages.success(request, f'{estudante.nome} marka ona "Passa" ba tinan ne\'e.')
        else:
            messages.error(request, f'{estudante.nome} seidauk iha matrikula ba ano atuál.')
    return redirect('estudante-passa-list')


@admin_required
def estudante_passa_bulk_view(request):
    if request.method != 'POST':
        return redirect('estudante-list')
    ec_ids = request.POST.getlist('ec_ids')
    active_ano = Ano.objects.filter(is_active=True).first()
    if not ec_ids or not active_ano:
        messages.warning(request, "Seidauk hili estudante ida ba marka Passa.")
    else:
        eligible = EstudanteClasse.objects.filter(
            id__in=ec_ids, ano=active_ano, estudante__is_active=True,
        ).exclude(is_passa=True)
        count = eligible.update(is_passa=True)
        skipped = len(ec_ids) - count
        if count:
            messages.success(request, f'{count} estudante marka ona "Passa" ba tinan ne\'e.')
        if skipped:
            messages.warning(request, f'{skipped} estudante la valida ona (la elegivel).')
    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('estudante-list')


@not_teacher_required
def estudante_passa_list_view(request):
    passados = EstudanteClasse.objects.filter(
        ano__is_active=True, is_passa=True,
    ).select_related('estudante', 'classe', 'turma', 'departamentu').order_by(
        'classe__classe', 'turma__turma', 'estudante__nome'
    )
    return render(request, 'estudante/estudantePassa/list.html', {'passados': passados})


# =============================================================================
# REINSKRISAUN ESTUDANTE (Re-enrollment)
# =============================================================================

def _reinskrisaun_anos():
    """Return (active_ano, last_ano) — the previous academic year to re-enroll from."""
    active_ano = Ano.objects.filter(is_active=True).first()
    last_ano = None
    if active_ano:
        last_ano = Ano.objects.filter(
            is_active=False, ano__lt=active_ano.ano,
        ).order_by('-ano').first()
    return active_ano, last_ano


def _next_classe_map():
    """Map each Classe id -> the next Classe (None for the final grade)."""
    classe_order = list(Classe.objects.order_by('classe'))
    return {
        classe_order[i].id: classe_order[i + 1]
        for i in range(len(classe_order) - 1)
    }


@not_teacher_required
def estudante_reinskrisaun_list_view(request):
    """Classe x Departamentu matrix of re-enrollment progress (counts only)."""
    active_ano, last_ano = _reinskrisaun_anos()

    rows = []
    departments = []
    if active_ano and last_ano:
        reenrolled_ids = set(
            EstudanteClasse.objects.filter(ano=active_ano)
            .values_list('estudante_id', flat=True)
        )
        last_year_ecs = EstudanteClasse.objects.filter(
            ano=last_ano, estudante__is_active=True, estudante__is_delete=False,
        ).only('estudante_id', 'classe_id', 'departamentu_id', 'is_passa')

        # matrix[(classe_id, dep_id)] = {cream, green, blue, repete}
        matrix = {}
        present_classe_ids = set()
        present_dep_ids = set()
        for ec in last_year_ecs:
            present_classe_ids.add(ec.classe_id)
            present_dep_ids.add(ec.departamentu_id)
            cell = matrix.setdefault(
                (ec.classe_id, ec.departamentu_id),
                {'cream': 0, 'green': 0, 'blue': 0, 'repete': 0},
            )
            if ec.is_passa:
                cell['cream'] += 1
                if ec.estudante_id in reenrolled_ids:
                    cell['blue'] += 1
                else:
                    cell['green'] += 1
            else:
                cell['repete'] += 1

        departments = list(
            Departamento.objects.filter(id__in=present_dep_ids).order_by('departamento')
        )
        classes = list(
            Classe.objects.filter(id__in=present_classe_ids).order_by('classe')
        )
        for cl in classes:
            cells = []
            for dep in departments:
                counts = matrix.get((cl.id, dep.id), {'cream': 0, 'green': 0, 'blue': 0, 'repete': 0})
                cells.append({'departamentu': dep, **counts})
            rows.append({'classe': cl, 'cells': cells})

    dept_totals = [
        {
            k: sum(row['cells'][i][k] for row in rows)
            for k in ('cream', 'green', 'blue', 'repete')
        }
        for i in range(len(departments))
    ]

    return render(request, 'estudante/estudanteReinskrisaun/list.html', {
        'rows': rows,
        'departments': departments,
        'dept_totals': dept_totals,
        'active_ano': active_ano,
        'last_ano': last_ano,
    })


def _reinskrisaun_drill(request, classe_id, departamentu_id, kind, title):
    """Shared drill-down list for one (classe, departamentu) cell of the matrix.

    kind: 'total' (cream) | 'pending' (green) | 'done' (blue) | 'repete'.
    """
    active_ano, last_ano = _reinskrisaun_anos()
    classe = get_object_or_404(Classe, pk=classe_id)
    departamentu = get_object_or_404(Departamento, pk=departamentu_id)

    enriched = []
    turma_options = Turma.objects.none()
    turma_filter = request.GET.get('turma', '').strip()

    if active_ano and last_ano:
        base = EstudanteClasse.objects.filter(
            ano=last_ano, classe_id=classe_id, departamentu_id=departamentu_id,
            estudante__is_active=True, estudante__is_delete=False,
        ).select_related('estudante', 'classe', 'turma', 'departamentu')

        student_ids = list(base.values_list('estudante_id', flat=True))
        active_map = {
            ec.estudante_id: ec
            for ec in EstudanteClasse.objects.filter(
                ano=active_ano, estudante_id__in=student_ids,
            ).select_related('classe', 'turma', 'departamentu')
        }
        reenrolled_ids = set(active_map.keys())

        if kind == 'total':
            rows_qs = base.filter(is_passa=True)
        elif kind == 'pending':
            rows_qs = base.filter(is_passa=True).exclude(estudante_id__in=reenrolled_ids)
        elif kind == 'done':
            rows_qs = base.filter(is_passa=True, estudante_id__in=reenrolled_ids)
        else:  # repete
            rows_qs = base.filter(Q(is_passa=False) | Q(is_passa__isnull=True))

        next_map = _next_classe_map()
        for ec in rows_qs.order_by('turma__turma', 'estudante__nome'):
            ec.novo_ec = active_map.get(ec.estudante_id)
            ec.has_reenrolled = ec.novo_ec is not None
            ec.suggested_classe = next_map.get(ec.classe_id) if ec.is_passa else ec.classe
            enriched.append(ec)

        # Turma dropdown source: current-year turma for 'done' (blue), else last-year turma.
        if kind == 'done':
            turma_ids = {ec.novo_ec.turma_id for ec in enriched if ec.novo_ec}
        else:
            turma_ids = {ec.turma_id for ec in enriched}
        turma_options = Turma.objects.filter(id__in=turma_ids).order_by('turma')

        if turma_filter:
            if kind == 'done':
                enriched = [ec for ec in enriched if ec.novo_ec and str(ec.novo_ec.turma_id) == turma_filter]
            else:
                enriched = [ec for ec in enriched if str(ec.turma_id) == turma_filter]

    # Bulk reinskrisaun (Mode A/B) only applies to the 'pending' drill — the target
    # classe is always this cell's own next-classe, never user-chosen.
    target_classe = None
    bulk_form = None
    if kind == 'pending' and active_ano and last_ano:
        target_classe = _next_classe_map().get(int(classe_id))
        if target_classe:
            bulk_form = ReinskrisaunBulkTurmaForm()

    return render(request, 'estudante/estudanteReinskrisaun/drill_list.html', {
        'title': title,
        'kind': kind,
        'classe': classe,
        'departamentu': departamentu,
        'active_ano': active_ano,
        'last_ano': last_ano,
        'rows': enriched,
        'turma_options': turma_options,
        'turma_filter': turma_filter,
        'target_classe': target_classe,
        'bulk_form': bulk_form,
    })


@not_teacher_required
def estudante_reinskrisaun_total_view(request, classe_id, departamentu_id):
    return _reinskrisaun_drill(request, classe_id, departamentu_id, 'total', 'Total Passa')


@not_teacher_required
def estudante_reinskrisaun_pendente_view(request, classe_id, departamentu_id):
    return _reinskrisaun_drill(request, classe_id, departamentu_id, 'pending', 'Prepara Reinskrisaun')


@not_teacher_required
def estudante_reinskrisaun_ona_view(request, classe_id, departamentu_id):
    return _reinskrisaun_drill(request, classe_id, departamentu_id, 'done', 'Ona Reinskrisaun')


@not_teacher_required
def estudante_reinskrisaun_repete_view(request, classe_id, departamentu_id):
    return _reinskrisaun_drill(request, classe_id, departamentu_id, 'repete', 'Seidauk Passa (Repete)')


def _reinskrisaun_bulk_eligible(classe_id, departamentu_id, active_ano, last_ano, ec_ids):
    """Shared eligibility query for both bulk reinskrisaun modes."""
    reenrolled_ids = set(
        EstudanteClasse.objects.filter(ano=active_ano).values_list('estudante_id', flat=True)
    )
    return EstudanteClasse.objects.filter(
        id__in=ec_ids, ano=last_ano, classe_id=classe_id, departamentu_id=departamentu_id,
        is_passa=True, estudante__is_active=True,
    ).exclude(estudante_id__in=reenrolled_ids).select_related('estudante', 'turma')


def _reinskrisaun_bulk_redirect(request, classe_id, departamentu_id):
    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('estudante-reinskrisaun-pendente', classe_id=classe_id, departamentu_id=departamentu_id)


@admin_required
def estudante_reinskrisaun_bulk_direct_view(request, classe_id, departamentu_id):
    """Mode A — one click, no form: promote each selected student straight to
    the classe's own computed next-classe, keeping their own prior turma."""
    if request.method != 'POST':
        return redirect('estudante-reinskrisaun-pendente', classe_id=classe_id, departamentu_id=departamentu_id)

    ec_ids = request.POST.getlist('ec_ids')
    active_ano, last_ano = _reinskrisaun_anos()

    if active_ano and active_ano.is_end:
        messages.error(request, f"Tinan letivu {active_ano.ano} ona remata. Labele rejista reinskrisaun foun ba tinan ne'e.")
        return _reinskrisaun_bulk_redirect(request, classe_id, departamentu_id)

    target_classe = _next_classe_map().get(int(classe_id)) if active_ano and last_ano else None

    if not ec_ids or not active_ano or not last_ano or not target_classe:
        messages.warning(request, "Seidauk hili estudante, ka klase ne'e la iha 'próximu klase'.")
    else:
        old_ecs = _reinskrisaun_bulk_eligible(classe_id, departamentu_id, active_ano, last_ano, ec_ids)
        success = 0
        with transaction.atomic():
            for old_ec in old_ecs:
                _, created = EstudanteClasse.objects.get_or_create(
                    estudante=old_ec.estudante, ano=active_ano,
                    classe=target_classe, turma=old_ec.turma,
                    defaults={'departamentu_id': departamentu_id, 'data_enrollment': timezone.now().date()},
                )
                if created:
                    EstudanteTransfer.objects.filter(
                        estudante=old_ec.estudante, estudante_classe__isnull=True,
                    ).update(estudante_classe=old_ec.estudante.estudanteclasse_set.filter(
                        ano=active_ano, classe=target_classe, turma=old_ec.turma,
                    ).first())
                    success += 1
        skipped = len(ec_ids) - success
        if success:
            messages.success(request, f"{success} estudante reinskrisaun ho susesu ba {target_classe}.")
        if skipped:
            messages.warning(request, f"{skipped} estudante la valida ona (la elegivel ka ona reinskrisaun).")

    return _reinskrisaun_bulk_redirect(request, classe_id, departamentu_id)


@admin_required
def estudante_reinskrisaun_bulk_form_view(request, classe_id, departamentu_id):
    """Mode B — select students then fill a shared form. The form only exposes
    Turma; the target Classe always comes from this URL, never from POST data."""
    if request.method != 'POST':
        return redirect('estudante-reinskrisaun-pendente', classe_id=classe_id, departamentu_id=departamentu_id)

    ec_ids = request.POST.getlist('ec_ids')
    active_ano, last_ano = _reinskrisaun_anos()

    if active_ano and active_ano.is_end:
        messages.error(request, f"Tinan letivu {active_ano.ano} ona remata. Labele rejista reinskrisaun foun ba tinan ne'e.")
        return _reinskrisaun_bulk_redirect(request, classe_id, departamentu_id)

    target_classe = _next_classe_map().get(int(classe_id)) if active_ano and last_ano else None
    form = ReinskrisaunBulkTurmaForm(request.POST)

    if not ec_ids or not active_ano or not last_ano or not target_classe or not form.is_valid():
        messages.error(request, "Formuláriu la valida ka seidauk hili estudante.")
    else:
        old_ecs = _reinskrisaun_bulk_eligible(classe_id, departamentu_id, active_ano, last_ano, ec_ids)
        turma = form.cleaned_data['turma']
        success = 0
        with transaction.atomic():
            for old_ec in old_ecs:
                new_ec, created = EstudanteClasse.objects.get_or_create(
                    estudante=old_ec.estudante, ano=active_ano,
                    classe=target_classe, turma=turma,
                    defaults={
                        'departamentu_id': departamentu_id,
                        'data_enrollment': form.cleaned_data['data_enrollment'],
                        'is_mid_year_transfer': form.cleaned_data['is_mid_year_transfer'],
                    },
                )
                if created:
                    EstudanteTransfer.objects.filter(
                        estudante=old_ec.estudante, estudante_classe__isnull=True,
                    ).update(estudante_classe=new_ec)
                    success += 1
        skipped = len(ec_ids) - success
        if success:
            messages.success(request, f"{success} estudante reinskrisaun ho susesu ba {target_classe} / {turma}.")
        if skipped:
            messages.warning(request, f"{skipped} estudante la valida ona (la elegivel ka ona reinskrisaun).")

    return _reinskrisaun_bulk_redirect(request, classe_id, departamentu_id)


# =============================================================================
# ALUMNI (Graduation)
# =============================================================================

@not_teacher_required
def estudante_alumni_candidates_view(request):
    candidates = EstudanteClasse.objects.filter(
        ano__is_active=True, classe__classe__startswith='12',
        is_passa=True, estudante__is_alumni=False, estudante__is_active=True,
    ).select_related('estudante', 'classe', 'turma', 'departamentu')

    departamentu_filter = request.GET.get('departamentu', '').strip()
    if departamentu_filter:
        candidates = candidates.filter(departamentu_id=departamentu_filter)

    classe_filter = request.GET.get('classe', '').strip()
    if classe_filter:
        candidates = candidates.filter(classe_id=classe_filter)

    turma_filter = request.GET.get('turma', '').strip()
    if turma_filter:
        candidates = candidates.filter(turma_id=turma_filter)

    candidates = candidates.order_by('turma__turma', 'estudante__nome')

    return render(request, 'estudante/estudanteAlumni/candidates.html', {
        'candidates': candidates,
        'departamentu_filter': departamentu_filter,
        'classe_filter': classe_filter,
        'turma_filter': turma_filter,
        'departamentu_list': Departamento.objects.all(),
        'classe_list': Classe.objects.filter(classe__startswith='12'),
        'turma_list': Turma.objects.all(),
        'has_filters': any([departamentu_filter, classe_filter, turma_filter]),
    })


@admin_required
def estudante_alumni_create_view(request, pk):
    estudante = get_object_or_404(Estudante, pk=pk)
    if request.method == 'POST':
        active_ano = Ano.objects.filter(is_active=True).first()
        if not active_ano:
            messages.error(request, "Seidauk iha tinan letivu aktivu.")
            return redirect('estudante-alumni-candidates')
        grad_classe = estudante.estudanteclasse_set.filter(
            ano=active_ano, classe__classe__startswith='12',
        ).order_by('-data_enrollment').first()
        if not grad_classe:
            messages.error(request, f"{estudante.nome} seidauk iha matrikula grau-12 ba tinan ne'e.")
        else:
            EstudanteAlumni.objects.create(
                estudante=estudante, estudante_classe=grad_classe,
                data_alumni=timezone.now().date(), ano=active_ano,
            )
            estudante.is_alumni = True
            estudante.is_active = False
            estudante.save(update_fields=['is_alumni', 'is_active'])
            messages.success(request, f'{estudante.nome} hatama ona ba Alumni.')
    return redirect('estudante-alumni-candidates')


@admin_required
def estudante_alumni_bulk_create_view(request):
    if request.method != 'POST':
        return redirect('estudante-alumni-candidates')

    active_ano = Ano.objects.filter(is_active=True).first()
    if not active_ano:
        messages.error(request, "Seidauk iha tinan letivu aktivu.")
        return redirect('estudante-alumni-candidates')

    ec_ids = request.POST.getlist('ec_ids')
    if not ec_ids:
        messages.warning(request, "Seidauk hili estudante ida ba Alumni.")
        return redirect('estudante-alumni-candidates')

    eligible = EstudanteClasse.objects.filter(
        id__in=ec_ids, ano=active_ano, classe__classe__startswith='12',
        is_passa=True, estudante__is_alumni=False, estudante__is_active=True,
    ).select_related('estudante')

    success_count = 0
    with transaction.atomic():
        for grad_classe in eligible:
            estudante = grad_classe.estudante
            EstudanteAlumni.objects.create(
                estudante=estudante, estudante_classe=grad_classe,
                data_alumni=timezone.now().date(), ano=active_ano,
            )
            estudante.is_alumni = True
            estudante.is_active = False
            estudante.save(update_fields=['is_alumni', 'is_active'])
            success_count += 1

    skipped = len(ec_ids) - success_count
    if success_count:
        messages.success(request, f'{success_count} estudante hatama ona ba Alumni.')
    if skipped:
        messages.warning(request, f'{skipped} estudante la valida ona (la elegivel) ka hetan sai husi lista.')
    return redirect('estudante-alumni-candidates')


@not_teacher_required
def estudante_alumni_list_view(request):
    qs = EstudanteAlumni.objects.select_related('estudante', 'ano', 'estudante_classe__departamentu')

    ano_filter = request.GET.get('ano', '').strip()
    if ano_filter:
        qs = qs.filter(ano_id=ano_filter)

    departamentu_filter = request.GET.get('departamentu', '').strip()
    if departamentu_filter:
        qs = qs.filter(estudante_classe__departamentu_id=departamentu_filter)

    alumni_list = list(qs.order_by('-ano__ano', 'estudante__nome'))

    for alum in alumni_list:
        alum.departamentu_display = alum.estudante_classe.departamentu

    return render(request, 'estudante/estudanteAlumni/list.html', {
        'alumni_history': alumni_list,
        'ano_filter': ano_filter,
        'departamentu_filter': departamentu_filter,
        'ano_list': Ano.objects.order_by('-ano'),
        'departamentu_list': Departamento.objects.all(),
    })


# =============================================================================
# ESTUDANTE BA PROFESSOR (Teacher's own class roster — view-only)
# =============================================================================

@teacher_required
def estudante_classe_view(request):
    try:
        professor = request.user.professoruser.professor
    except Exception:
        messages.error(request, 'Perfil professor la hetan.')
        return redirect('dashboard')

    active_ano = Ano.objects.filter(is_active=True).first()
    pairs = []
    if active_ano:
        pairs = list(ProfessorClasse.objects.filter(
            professor=professor, ano=active_ano,
        ).values_list('classe_id', 'turma_id'))

    estudantes = EstudanteClasse.objects.none()
    if pairs:
        q = Q()
        for classe_id, turma_id in pairs:
            q |= Q(classe_id=classe_id, turma_id=turma_id)
        estudantes = EstudanteClasse.objects.filter(q, ano=active_ano).select_related(
            'estudante', 'classe', 'turma', 'departamentu',
        ).order_by('classe__classe', 'turma__turma', 'estudante__nome')

    return render(request, 'estudante/estudanteClasse/professor_list.html', {
        'estudantes': estudantes,
        'has_assignment': bool(pairs),
    })
