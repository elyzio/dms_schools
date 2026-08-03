import os
from django.utils import timezone

def unique_filename(base_name, ext):
    timestamp = timezone.now().strftime("%Y%m%d%H%M%S")
    return f"{base_name}_{timestamp}.{ext}"

HISTORY_TYPE_LABELS = {'+': 'Kria', '~': 'Altera', '-': 'Hamoos'}

HISTORY_FIELDS_EXCLUDED = {'updated_at', 'created_at'}

ESTUDANTE_FIELD_LABELS = {
    'numero_estudante': 'N.º Estudante', 'emis': 'EMIS', 'nome': 'Naran', 'sexu': 'Sexu',
    'data_moris': 'Data Moris', 'fatin_moris': 'Fatin Moris', 'nacionalidade': 'Nasionalidade',
    'distrito': 'Distritu', 'subdistrito': 'Subdistritu', 'suco': 'Suku', 'aldeia': 'Aldeia',
    'kontatu': 'Kontatu', 'hela_fatin': 'Hela Fatin', 'is_active': 'Ativu',
    'is_transfer': 'Transferidu', 'is_alumni': 'Alumni', 'is_delete': 'Hamoos',
    'data_matricula': 'Data Matrikula', 'imagem': 'Foto',
    'classe': 'Klase', 'turma': 'Turma', 'ano': 'Ano Akademiku', 'departamentu': 'Departamentu',
    'is_passa': 'Estadu Aprovasaun', 'average_score': 'Média', 'obs_passa': 'Observasaun Aprovasaun',
    'tipo': 'Tipu Transferénsia', 'from_eskola': 'Eskola Orijen', 'ba_eskola': 'Eskola Destinu',
    'data_transfer': 'Data Transferénsia', 'data_aseita': 'Data Aseita', 'obs': 'Observasaun',
    'data_alumni': 'Data Alumni',
}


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


def _describe_estudante_root(record, prev):
    """Describe an Estudante.history entry. Returns (description, ano_akademiku)."""
    if record.history_type != '~' or prev is None:
        return '', None
    changed = _changed_fields(record, prev)

    if changed.get('is_active') == (True, False) and changed.get('is_alumni') == (False, True):
        from .models import EstudanteAlumni
        candidates = list(EstudanteAlumni.objects.filter(estudante_id=record.id).select_related('ano'))
        alumni = min(
            candidates, key=lambda a: abs((a.data_alumni - record.history_date.date()).days),
        ) if candidates else None
        if alumni:
            return f"Estudante remata edukasaun no sai Alumni iha tinan {alumni.ano.ano}.", str(alumni.ano.ano)
        return "Estudante muda ba estadu Alumni.", None

    if changed.get('is_active') == (True, False) and changed.get('is_transfer') == (False, True):
        from .models import EstudanteTransfer
        candidates = list(EstudanteTransfer.objects.filter(estudante_id=record.id, tipo='OUT'))
        transfer = min(
            candidates, key=lambda t: abs((t.data_transfer - record.history_date.date()).days),
        ) if candidates else None
        if transfer:
            return f"Estudante transfere sai ba {transfer.ba_eskola} iha {transfer.data_transfer}.", None
        return "Estudante transfere sai husi eskola.", None

    if changed.get('is_delete') == (False, True):
        return "Rejistu estudante hamoos husi sistema.", None

    if changed.get('is_active') == (False, True):
        return "Estudante reativa fila husi estadu inativu.", None

    return _humanize_changes(changed, ESTUDANTE_FIELD_LABELS), None


def _describe_estudante_classe(record, prev):
    """Describe an EstudanteClasse.history entry. Returns (description, ano_akademiku)."""
    ano_akademiku = str(_safe(lambda: record.ano.ano, '')) or None

    if record.history_type == '+':
        from .models import EstudanteClasse, EstudanteTransfer
        in_transfer = EstudanteTransfer.objects.filter(
            estudante_classe_id=record.id, tipo='IN',
        ).first()
        if in_transfer:
            return f"Estudante tama husi transferénsia husi {in_transfer.from_eskola}.", ano_akademiku

        prior = (
            EstudanteClasse.objects
            .filter(estudante_id=record.estudante_id, ano__ano__lt=record.ano.ano)
            .select_related('departamentu', 'classe', 'turma', 'ano')
            .order_by('-ano__ano')
            .first()
        )
        if prior:
            return (
                f"Reinskrisaun husi {prior.departamentu}/{prior.classe}/{prior.turma} ({prior.ano.ano}) "
                f"ba {record.departamentu}/{record.classe}/{record.turma} ({record.ano.ano}).",
                ano_akademiku,
            )
        return "Matrikula foun — estudante foun ba sistema.", ano_akademiku

    if record.history_type == '~' and prev is not None:
        changed = _changed_fields(record, prev)
        if changed.get('is_passa') and changed['is_passa'][1] is True and changed['is_passa'][0] in (None, False):
            return f"Estudante marka aprova iha {record.classe}/{record.turma} ({record.ano.ano}).", ano_akademiku
        return _humanize_changes(changed, ESTUDANTE_FIELD_LABELS), ano_akademiku

    return '', ano_akademiku


def _describe_estudante_transfer(record, prev):
    changed = _changed_fields(record, prev)
    ano_akademiku = None
    if record.estudante_classe_id:
        ano_akademiku = str(_safe(lambda: record.estudante_classe.ano.ano, '')) or None
    if record.history_type == '~':
        return _humanize_changes(changed, ESTUDANTE_FIELD_LABELS), ano_akademiku
    return '', ano_akademiku


def _describe_estudante_alumni(record, prev):
    changed = _changed_fields(record, prev)
    ano_akademiku = str(_safe(lambda: record.ano.ano, '')) or None
    if record.history_type == '~':
        return _humanize_changes(changed, ESTUDANTE_FIELD_LABELS), ano_akademiku
    return '', ano_akademiku


def build_estudante_timeline(estudante):
    """Merge Estudante + EstudanteClasse + EstudanteTransfer + EstudanteAlumni
    historical records for one student into a single chronological feed."""
    from .models import EstudanteClasse, EstudanteTransfer, EstudanteAlumni

    entries = []

    for record in estudante.history.all():
        prev = record.prev_record
        description, ano_akademiku = _describe_estudante_root(record, prev)
        entries.append({
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': 'Dadus Estudante',
            'detail': _diff_summary(record) if record.history_type == '~' else '',
            'reason': '',
            'description': description,
            'ano_akademiku': ano_akademiku,
        })

    for record in EstudanteClasse.history.filter(estudante=estudante):
        prev = record.prev_record
        description, ano_akademiku = _describe_estudante_classe(record, prev)
        label = f"Matrikula {_safe(lambda: record.ano.ano)} — Klase {_safe(lambda: record.classe.classe)}{_safe(lambda: record.turma.turma, '')}"
        entries.append({
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': label,
            'detail': _diff_summary(record) if record.history_type == '~' else '',
            'reason': _safe(lambda: record.obs_passa, ''),
            'description': description,
            'ano_akademiku': ano_akademiku,
        })

    for record in EstudanteTransfer.history.filter(estudante=estudante):
        prev = record.prev_record
        description, ano_akademiku = _describe_estudante_transfer(record, prev)
        label = f"Transferénsia ({_safe(lambda: record.get_tipo_display())})"
        entries.append({
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': label,
            'detail': _diff_summary(record) if record.history_type == '~' else '',
            'reason': _safe(lambda: record.obs, ''),
            'description': description,
            'ano_akademiku': ano_akademiku,
        })

    for record in EstudanteAlumni.history.filter(estudante=estudante):
        prev = record.prev_record
        description, ano_akademiku = _describe_estudante_alumni(record, prev)
        label = f"Alumni {_safe(lambda: record.ano.ano)}"
        entries.append({
            'date': record.history_date,
            'user': record.history_user,
            'history_type': record.history_type,
            'action': HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
            'label': label,
            'detail': _diff_summary(record) if record.history_type == '~' else '',
            'reason': _safe(lambda: record.obs, ''),
            'description': description,
            'ano_akademiku': ano_akademiku,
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