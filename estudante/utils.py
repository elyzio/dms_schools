import os
from django.utils import timezone

def unique_filename(base_name, ext):
    timestamp = timezone.now().strftime("%Y%m%d%H%M%S")
    return f"{base_name}_{timestamp}.{ext}"

HISTORY_TYPE_LABELS = {'+': 'Kria', '~': 'Altera', '-': 'Hamoos'}

HISTORY_FIELDS_EXCLUDED = {'updated_at', 'created_at'}


def _safe(getter, default='—'):
    try:
        value = getter()
        return value if value not in (None, '') else default
    except Exception:
        return default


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


def build_estudante_timeline(estudante):
    """Merge Estudante + EstudanteClasse + EstudanteTransfer + EstudanteAlumni
    historical records for one student into a single chronological feed."""
    from .models import EstudanteClasse, EstudanteTransfer, EstudanteAlumni

    entries = []

    for record in estudante.history.all():
        entries.append({
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': 'Dadus Estudante',
            'detail': _diff_summary(record) if record.history_type == '~' else '',
        })

    for record in EstudanteClasse.history.filter(estudante=estudante):
        label = f"Matrikula {_safe(lambda: record.ano.ano)} — Klase {_safe(lambda: record.classe.classe)}{_safe(lambda: record.turma.turma, '')}"
        entries.append({
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': label,
            'detail': _diff_summary(record) if record.history_type == '~' else '',
        })

    for record in EstudanteTransfer.history.filter(estudante=estudante):
        label = f"Transferénsia ({_safe(lambda: record.get_tipo_display())})"
        entries.append({
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': label,
            'detail': _diff_summary(record) if record.history_type == '~' else '',
        })

    for record in EstudanteAlumni.history.filter(estudante=estudante):
        label = f"Alumni {_safe(lambda: record.ano.ano)}"
        entries.append({
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': label,
            'detail': _diff_summary(record) if record.history_type == '~' else '',
        })

    entries.sort(key=lambda e: e['date'], reverse=True)
    return entries

def img_est(instance, filename):
    # Path: estudante/<emis>/img/<filename>
    ext = filename.split('.')[-1]
    emis = instance.emis or "sem_emis"
    return os.path.join("estudante", emis, "img", f"{emis}.{ext}")

def doc_est(instance, filename):
    # Path: estudante/<emis>/docs/<filename>_<doc_type>
    ext = filename.split('.')[-1]
    emis = instance.estudante.emis or "sem_emis"
    doc_type = instance.tipo_dokumentu.lower()
    base_name = f"{emis}_{doc_type}"
    final_name = unique_filename(base_name, ext)
    return os.path.join("estudante", emis, "docs", final_name)