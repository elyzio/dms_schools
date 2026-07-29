import os
import re
from django.utils import timezone

def unique_filename(base_name, ext):
    timestamp = timezone.now().strftime("%Y%m%d%H%M%S")
    return f"{base_name}_{timestamp}.{ext}"

HISTORY_TYPE_LABELS = {'+': 'Kria', '~': 'Altera', '-': 'Hamoos'}

HISTORY_FIELDS_EXCLUDED = {'updated_at', 'created_at'}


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