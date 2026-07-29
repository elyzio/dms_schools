from django.urls import path
from .views import (
    ProfessorListView, ProfessorDetailView, ProfessorHistoryView, ProfessorMyProfileView,
    ProfessorKareraHistoryView, ProfessorSituasaunHistoryView,
    ProfessorKlasseAtribuisaunHistoryView, ProfessorMateriaAtribuisaunHistoryView,
    professor_karera_create_view, professor_situasaun_create_view,
    professor_karera_update_view, professor_situasaun_update_view,
    ProfessorCreateView, ProfessorUpdateView, ProfessorSelfUpdateView,
    professor_delete_view,
    ProfessorUserPasswordChangeView,
    ProfessorMateriaListView, ProfessorMateriaCreateView,
    ProfessorMateriaUpdateView, professor_materia_delete_view,
    ProfessorClasseListView, ProfessorClasseCreateView,
    ProfessorClasseUpdateView, professor_klasse_delete_view,
)

urlpatterns = [
    path('', ProfessorListView.as_view(), name='professor-list'),
    path('meu-perfil/', ProfessorMyProfileView.as_view(), name='professor-my-profile'),
    path('meu-perfil/editar/', ProfessorSelfUpdateView.as_view(), name='professor-self-update'),
    path('criar/', ProfessorCreateView.as_view(), name='professor-create'),

    path('materia/', ProfessorMateriaListView.as_view(), name='professor-materia-list'),
    path('materia/criar/', ProfessorMateriaCreateView.as_view(), name='professor-materia-create'),
    path('materia/<int:pk>/editar/', ProfessorMateriaUpdateView.as_view(), name='professor-materia-update'),
    path('materia/<int:pk>/eliminar/', professor_materia_delete_view, name='professor-materia-delete'),

    path('klasse/', ProfessorClasseListView.as_view(), name='professor-klasse-list'),
    path('klasse/criar/', ProfessorClasseCreateView.as_view(), name='professor-klasse-create'),
    path('klasse/<int:pk>/editar/', ProfessorClasseUpdateView.as_view(), name='professor-klasse-update'),
    path('klasse/<int:pk>/eliminar/', professor_klasse_delete_view, name='professor-klasse-delete'),

    path('<int:pk>/', ProfessorDetailView.as_view(), name='professor-detail'),
    path('<int:pk>/istoria/', ProfessorHistoryView.as_view(), name='professor-history'),
    path('<int:pk>/karera/', ProfessorKareraHistoryView.as_view(), name='professor-karera-history'),
    path('<int:pk>/karera/foun/', professor_karera_create_view, name='professor-karera-create'),
    path('<int:pk>/karera/<int:karera_pk>/editar/', professor_karera_update_view, name='professor-karera-update'),
    path('<int:pk>/situasaun/', ProfessorSituasaunHistoryView.as_view(), name='professor-situasaun-history'),
    path('<int:pk>/situasaun/foun/', professor_situasaun_create_view, name='professor-situasaun-create'),
    path('<int:pk>/situasaun/<int:estadu_pk>/editar/', professor_situasaun_update_view, name='professor-situasaun-update'),
    path('<int:pk>/klasse/istoria/', ProfessorKlasseAtribuisaunHistoryView.as_view(), name='professor-klasse-atribuisaun-history'),
    path('<int:pk>/materia/istoria/', ProfessorMateriaAtribuisaunHistoryView.as_view(), name='professor-materia-atribuisaun-history'),
    path('<int:pk>/editar/', ProfessorUpdateView.as_view(), name='professor-update'),
    path('<int:pk>/eliminar/', professor_delete_view, name='professor-delete'),
    path('<int:pk>/user/password/', ProfessorUserPasswordChangeView.as_view(), name='professor-user-password'),
]
