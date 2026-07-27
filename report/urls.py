from django.urls import path
from .views import (
    grafiku_view,
    tabela_view,
    report_estudante_list_view,
    report_professor_list_view,
    report_estudante_active_table_view,
    report_estudante_active_chart_view,
    report_estudante_trend_view,
    report_alumni_years_view,
    report_alumni_chart_view,
    report_alumni_year_detail_view,
    report_teacher_table_view,
    report_teacher_chart_view,
    report_teacher_grau_eskalaon_view,
    report_teacher_grau_eskalaon_detail_view,
    report_transferensia_table_view,
    report_transferensia_chart_view,
)

urlpatterns = [
    path('grafiku/', grafiku_view, name='report-grafiku'),
    path('tabela/', tabela_view, name='report-tabela'),
    path('estudante/', report_estudante_list_view, name='report-estudante-list'),
    path('professor/', report_professor_list_view, name='report-professor-list'),

    path('estudante/ativu/tabela/', report_estudante_active_table_view, name='report-estudante-active-table'),
    path('estudante/ativu/grafiku/', report_estudante_active_chart_view, name='report-estudante-active-chart'),
    path('estudante/kompara/', report_estudante_trend_view, name='report-estudante-trend'),

    path('alumni/', report_alumni_years_view, name='report-alumni-years'),
    path('alumni/grafiku/', report_alumni_chart_view, name='report-alumni-chart'),
    path('alumni/<int:ano_id>/', report_alumni_year_detail_view, name='report-alumni-year-detail'),

    path('funcionario/tabela/', report_teacher_table_view, name='report-teacher-table'),
    path('funcionario/grafiku/', report_teacher_chart_view, name='report-teacher-chart'),
    path('funcionario/grau-eskalaon/', report_teacher_grau_eskalaon_view, name='report-teacher-grau-eskalaon'),
    path(
        'funcionario/grau-eskalaon/<str:grau>/<str:eskalaon>/',
        report_teacher_grau_eskalaon_detail_view,
        name='report-teacher-grau-eskalaon-detail',
    ),

    path('transferensia/tabela/', report_transferensia_table_view, name='report-transferensia-table'),
    path('transferensia/grafiku/', report_transferensia_chart_view, name='report-transferensia-chart'),
]
