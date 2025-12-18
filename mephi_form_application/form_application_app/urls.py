from django.urls import path

from . import views

app_name = "form_application_app"

urlpatterns = [
    # Список всех доступных тестов
    path("", views.fa_list, name="fa_list"),
    # Страница прохождения теста (pk - id теста)
    path("<int:pk>/take/", views.take_form, name="take_fa"),
    # Страница с результатами прохождения  # noqa: RUF003
    path("<int:pk>/result/", views.fa_result, name="fa_result"),
    # Мои результаты
    path("my-results/", views.my_results, name="my_results"),
    # Детали моего результата (pk - id результата)
    path("my-result/<int:pk>/", views.my_result_detail, name="my_result_detail"),
]
