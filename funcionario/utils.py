import os
import re
from django.utils import timezone

def unique_filename(base_name, ext):
    timestamp = timezone.now().strftime("%Y%m%d%H%M%S")
    return f"{base_name}_{timestamp}.{ext}"

HISTORY_TYPE_LABELS = {'+': 'Kria', '~': 'Altera', '-': 'Hamoos'}

HISTORY_FIELDS_EXCLUDED = {'updated_at', 'created_at'}

PROFESSOR_FIELD_LABELS = {
    'nome': 'Naran', 'sexu': 'Sexu', 'eleitoral_prof': 'No. Eleitoral', 'emis_prof': 'No. EMIS',
    'data_moris': 'Data Moris', 'fatin_moris': 'Fatin Moris', 'nacionalidade': 'Nasionalidade',
    'distrito': 'Distritu', 'subdistrito': 'Subdistritu', 'suco': 'Suku', 'aldeia': 'Aldeia',
    'kontatu': 'Kontatu', 'hela_fatin': 'Hela Fatin', 'estadu': 'Estatutu',
    'nivel_akademiku': 'Nivel Akademiku', 'grau_akademiku': 'Grau Akademiku',
    'numero_funcionario': 'No. Funcionario', 'posisaun_prof': 'Pozisaun', 'grau': 'Grau',
    'eskalaon': 'Eskalaon', 'payroll': 'Payroll', 'data_contratacao': 'Data Kontratu',
    'is_active': 'Ativu', 'status_emprego': 'Situasaun Empregu', 'estadu_civil': 'Estadu Sivil',
    'email': 'Email', 'imagem': 'Foto', 'is_delete': 'Hamoos',
    'classe': 'Klase', 'turma': 'Turma', 'ano': 'Ano Akademiku', 'departamento': 'Departamentu',
    'is_class_teacher': 'Profesor Prinsipal', 'materia': 'Materia',
}


def _diff_summary(record):
    prev = record.prev_record
    if prev is None:
        return ''
    delta = record.diff_against(prev)
    parts = [
        f"{change.field}: {change.old} → {change.new}"
        for change in delta.changes
        if change.field not in HISTORY_FIELDS_EXCLUDED
    ]
    return '; '.join(parts)


def _changed_fields(record, prev):
    if prev is None:
        return {}
    delta = record.diff_against(prev)
    return {
        change.field: (change.old, change.new)
        for change in delta.changes
        if change.field not in HISTORY_FIELDS_EXCLUDED
    }


def _humanize_changes(changed, labels):
    parts = [f"{labels.get(field, field)}: {old} → {new}" for field, (old, new) in changed.items()]
    return '; '.join(parts)


def _describe_professor_root(record, prev):
    """Describe a Professor.history entry. Returns (description, ano_akademiku)."""
    if record.history_type != '~' or prev is None:
        return '', None
    changed = _changed_fields(record, prev)

    if changed.get('is_delete') == (False, True):
        return "Rejistu funcionariu hamoos husi sistema.", None

    if 'is_active' in changed:
        novo = 'Ativu' if changed['is_active'][1] else 'La-ativu'
        return f"Situasaun ativu troka ba {novo}.", None

    return _humanize_changes(changed, PROFESSOR_FIELD_LABELS), None


def _describe_professor_carreira(record, prev_row):
    if prev_row is None:
        return (
            f"Karera inisial: Grau {_safe(lambda: record.get_grau_display())} / "
            f"Eskalaon {_safe(lambda: record.eskalaon)}.",
            None,
        )
    if prev_row.grau == record.grau and prev_row.eskalaon == record.eskalaon:
        return (
            f"Karera atualiza (pozisaun/payroll) — Grau {_safe(lambda: record.get_grau_display())} / "
            f"Eskalaon {_safe(lambda: record.eskalaon)}.",
            None,
        )
    return (
        f"Karera troka husi Grau {_safe(lambda: prev_row.get_grau_display())} / Eskalaon {_safe(lambda: prev_row.eskalaon)} "
        f"ba Grau {_safe(lambda: record.get_grau_display())} / Eskalaon {_safe(lambda: record.eskalaon)}.",
        None,
    )


def _describe_professor_estadu(record, prev_row):
    is_active_now = (record.status_emprego == 'AKTIVU')
    ativu_label = 'Aktivu' if is_active_now else 'La-Aktivu'
    if prev_row is None:
        return (
            f"Situasaun inisial: {_safe(lambda: record.get_status_emprego_display())} ({ativu_label}).",
            None,
        )
    if prev_row.status_emprego == record.status_emprego and prev_row.estadu == record.estadu:
        return (
            f"Situasaun empregu atualiza — {_safe(lambda: record.get_status_emprego_display())} ({ativu_label}).",
            None,
        )
    return (
        f"Situasaun troka husi {_safe(lambda: prev_row.get_status_emprego_display())} "
        f"ba {_safe(lambda: record.get_status_emprego_display())} ({ativu_label}).",
        None,
    )


def _describe_professor_classe(record, prev):
    ano_akademiku = str(_safe(lambda: record.ano.ano, '')) or None
    if record.history_type == '+':
        return f"Atribuisaun klase foun — {record.classe}/Turma {record.turma} ({record.ano.ano}).", ano_akademiku
    if record.history_type == '~' and prev is not None:
        changed = _changed_fields(record, prev)
        return _humanize_changes(changed, PROFESSOR_FIELD_LABELS), ano_akademiku
    return '', ano_akademiku


def _describe_professor_materia(record, prev):
    if record.history_type == '+':
        return f"Atribuisaun materia foun — {record.materia} ({record.classe}).", None
    if record.history_type == '~' and prev is not None:
        changed = _changed_fields(record, prev)
        return _humanize_changes(changed, PROFESSOR_FIELD_LABELS), None
    return '', None


def build_professor_timeline(professor):
    """Chronological feed of Professor historical records."""
    entries = [
        {
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': 'Dadus Funcionariu',
            'detail': _diff_summary(record) if record.history_type == '~' else '',
        }
        for record in professor.history.all()
    ]
    entries.sort(key=lambda e: e['date'], reverse=True)
    return entries

def _safe(getter, default='—'):
    try:
        value = getter()
        return value if value not in (None, '') else default
    except Exception:
        return default


def build_professor_klasse_timeline(professor):
    """Chronological feed of this professor's ProfessorClasse (Atribuisaun Klase) historical records."""
    from .models import ProfessorClasse
    entries = [
        {
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': f"{_safe(lambda: record.classe.classe)} — Turma {_safe(lambda: record.turma.turma)} ({_safe(lambda: record.ano.ano)})",
            'detail': _diff_summary(record) if record.history_type == '~' else '',
        }
        for record in ProfessorClasse.history.filter(professor=professor)
    ]
    entries.sort(key=lambda e: e['date'], reverse=True)
    return entries


def build_professor_full_timeline(professor):
    """Merge Professor + ProfessorCarreira + ProfessorEstadu + ProfessorClasse +
    ProfessorMateria records for one professor into a single chronological feed.

    ProfessorCarreira/ProfessorEstadu have no HistoricalRecords of their own —
    each row IS already one event (an append-only career/status log), so they're
    read directly rather than via `.history`. ProfessorClasse/ProfessorMateria do
    carry HistoricalRecords, same as Professor itself.
    """
    from .models import ProfessorClasse, ProfessorMateria

    entries = []

    for record in professor.history.all():
        prev = record.prev_record
        description, ano_akademiku = _describe_professor_root(record, prev)
        entries.append({
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': 'Dadus Funcionariu',
            'detail': _diff_summary(record) if record.history_type == '~' else '',
            'reason': '',
            'description': description,
            'ano_akademiku': ano_akademiku,
        })

    all_carreira = list(professor.professorcarreira_set.order_by('data_efetiva', 'pk'))
    for idx, record in enumerate(all_carreira):
        prev_row = all_carreira[idx - 1] if idx > 0 else None
        description, ano_akademiku = _describe_professor_carreira(record, prev_row)
        entries.append({
            'date': record.created_at,
            'user': None,
            'history_type': '+',
            'action': HISTORY_TYPE_LABELS['+'],
            'label': f"Karera — Grau {_safe(lambda: record.grau)} / Eskalaon {_safe(lambda: record.eskalaon)}",
            'detail': (
                f"Pozisaun: {_safe(lambda: record.get_posisaun_prof_display())}; "
                f"Payroll: {_safe(lambda: record.payroll)}; "
                f"Data Efetiva: {_safe(lambda: record.data_efetiva)}"
            ),
            'reason': record.obs or '',
            'description': description,
            'ano_akademiku': ano_akademiku,
        })

    all_estadu = list(professor.professorestadu_set.order_by('data_efetiva', 'pk'))
    for idx, record in enumerate(all_estadu):
        prev_row = all_estadu[idx - 1] if idx > 0 else None
        description, ano_akademiku = _describe_professor_estadu(record, prev_row)
        entries.append({
            'date': record.created_at,
            'user': None,
            'history_type': '+',
            'action': HISTORY_TYPE_LABELS['+'],
            'label': f"Situasaun Empregu — {_safe(lambda: record.get_status_emprego_display())} / {_safe(lambda: record.get_estadu_display())}",
            'detail': f"Data Efetiva: {_safe(lambda: record.data_efetiva)}",
            'reason': record.obs or '',
            'description': description,
            'ano_akademiku': ano_akademiku,
        })

    for record in ProfessorClasse.history.filter(professor=professor):
        prev = record.prev_record
        description, ano_akademiku = _describe_professor_classe(record, prev)
        entries.append({
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': f"Atribuisaun Klase — {_safe(lambda: record.classe.classe)} / Turma {_safe(lambda: record.turma.turma)} ({_safe(lambda: record.ano.ano)})",
            'detail': _diff_summary(record) if record.history_type == '~' else '',
            'reason': '',
            'description': description,
            'ano_akademiku': ano_akademiku,
        })

    for record in ProfessorMateria.history.filter(professor=professor):
        prev = record.prev_record
        description, ano_akademiku = _describe_professor_materia(record, prev)
        entries.append({
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': f"Atribuisaun Materia — {_safe(lambda: record.materia.materia)} ({_safe(lambda: record.classe.classe)})",
            'detail': _diff_summary(record) if record.history_type == '~' else '',
            'reason': '',
            'description': description,
            'ano_akademiku': ano_akademiku,
        })

    entries.sort(key=lambda e: e['date'], reverse=True)
    return entries


def build_professor_materia_timeline(professor):
    """Chronological feed of this professor's ProfessorMateria (Atribuisaun Materia) historical records."""
    from .models import ProfessorMateria
    entries = [
        {
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': f"{_safe(lambda: record.materia.materia)} — {_safe(lambda: record.classe.classe)}",
            'detail': _diff_summary(record) if record.history_type == '~' else '',
        }
        for record in ProfessorMateria.history.filter(professor=professor)
    ]
    entries.sort(key=lambda e: e['date'], reverse=True)
    return entries


def sync_professor_karera(professor):
    """Recompute Professor's current career fields from the latest ProfessorCarreira row."""
    latest = professor.professorcarreira_set.order_by('-data_efetiva').first()
    if latest:
        professor.grau = latest.grau
        professor.eskalaon = latest.eskalaon
        professor.posisaun_prof = latest.posisaun_prof
        professor.payroll = latest.payroll
        professor.save()


def sync_professor_situasaun(professor):
    """Recompute Professor's current employment fields from the latest ProfessorEstadu row."""
    latest = professor.professorestadu_set.order_by('-data_efetiva').first()
    if latest:
        professor.status_emprego = latest.status_emprego
        professor.estadu = latest.estadu
        professor.save()


def normalize_name(name: str) -> str:
    return re.sub(r"\s+", "_", name.strip().lower()) if name else "sem_nome"

def img_prof(instance, filename):
    ext = filename.split('.')[-1]
    prof_name = normalize_name(getattr(instance, "nome", None))
    return os.path.join("funcionario", prof_name, "img", f"{prof_name}.{ext}")

def docs_prof(instance, filename):
    ext = filename.split('.')[-1]
    prof_name = normalize_name(getattr(instance, "nome", None))
    doc_type = instance.tipo_dokumentu.lower()
    base_name = f"{prof_name}_{doc_type}"
    final_name = unique_filename(base_name, ext)
    return os.path.join("funcionario", prof_name, "docs", final_name)