from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.shortcuts import render
from django.urls import reverse

from .models import Question
from .models import QuestionOption
from .models import Test
from .models import TestResult
from .models import UserAnswer

# --- Хелпер для сохранения результата (вызывается при завершении) ---


def _save_form_application_result(request, test_pk, answers_data):
    """
    Создает записи TestResult и UserAnswer по данным из сессии.
    Используется транзакция для надежности.
    """
    test = get_object_or_404(Test, pk=test_pk)

    with transaction.atomic():
        total_score = 0
        total_questions = test.questions.count()

        # Создание главного объекта результата
        result = TestResult.objects.create(
            respondent=request.user,
            test=test,
            total_questions=total_questions,
        )

        # Обработка ответов
        for q_id, opt_id in answers_data.items():
            question = get_object_or_404(Question, pk=q_id)
            selected_option = get_object_or_404(QuestionOption, pk=opt_id)

            is_correct = selected_option.is_correct
            if is_correct:
                total_score += 1

            # Создание записи об ответе пользователя  # noqa: RUF003
            UserAnswer.objects.create(
                test_result=result,
                question=question,
                selected_option=selected_option,
                is_correct=is_correct,
            )

        # Обновление итогового результата
        result.score = total_score
        result.percentage = (
            (total_score / total_questions) * 100 if total_questions > 0 else 0
        )
        result.save()

    return result


# --- Список тестов ---


@login_required
def fa_list(request):
    """Отображает список всех доступных тестов."""
    tests = Test.objects.all().order_by("title")
    return render(request, "form_application_app/fa_list.html", {"tests": tests})


# --- Пошаговое прохождение теста ---


@login_required
def take_form(request, pk):
    """
    Обрабатывает логику пошагового прохождения теста с использованием сессий.
    """  # noqa: RUF002
    test = get_object_or_404(Test, pk=pk)
    session_key = f"fa_{pk}_progress"

    # --- Инициализация сессии ---

    # Если сессии нет, инициализируем
    if session_key not in request.session:
        # Получаем все PK вопросов для данного теста
        question_ids = list(test.questions.values_list("pk", flat=True))

        request.session[session_key] = {
            "question_ids": question_ids,
            "current_index": 0,
            "user_answers": {},  # {q_id: option_id}
        }
        request.session.modified = True

    progress = request.session[session_key]

    # --- Логика POST-запроса (Ответ пользователя) ---

    if request.method == "POST":
        selected_option_pk = request.POST.get("option")
        current_q_id = progress["question_ids"][progress["current_index"]]

        if selected_option_pk:
            # Сохраняем ответ в сессию
            progress["user_answers"][current_q_id] = int(selected_option_pk)

            # Переходим к следующему вопросу
            progress["current_index"] += 1
            request.session.modified = True

            # Проверка: закончен ли тест?
            if progress["current_index"] >= len(progress["question_ids"]):
                # Тест закончен! Сохраняем результат в БД и очищаем сессию
                _save_form_application_result(request, pk, progress["user_answers"])
                del request.session[session_key]
                return redirect(reverse("form_application_app:fa_result", args=[pk]))

            # Редирект на ту же вьюху для отображения следующего вопроса
            return redirect(reverse("form_application_app:take_fa", args=[pk]))

    # --- Логика GET-запроса (Отображение вопроса) ---

    # Проверяем, не закончен ли тест (может произойти, если пользователь вручную ввел URL)  # noqa: E501
    if progress["current_index"] >= len(progress["question_ids"]):
        return redirect(reverse("form_application_app:fa_result", args=[pk]))

    # Получаем текущий вопрос
    current_q_id = progress["question_ids"][progress["current_index"]]
    question = get_object_or_404(Question, pk=current_q_id)

    context = {
        "test": test,
        "question": question,
        "current_number": progress["current_index"] + 1,
        "total_questions": len(progress["question_ids"]),
    }

    return render(request, "form_application_app/take_fa.html", context)


# --- Сводная таблица результатов ---


@login_required
def fa_result(request, pk):
    """Отображает сводную таблицу и результат последнего прохождения теста."""
    test = get_object_or_404(Test, pk=pk)

    # Ищем последний результат для данного пользователя и теста
    latest_result = (
        TestResult.objects.filter(respondent=request.user, test=test)
        .order_by("-created_at")
        .first()
    )

    if not latest_result:
        # Если результатов нет, отправляем обратно к списку тестов
        return redirect(reverse("form_application_app:fa_list"))

    # Получаем все ответы,
    # связанные с этим результатом, для сводной таблицы  # noqa: RUF003
    user_answers = latest_result.user_answers.select_related(
        "question",
        "selected_option",
    ).all()

    context = {
        "test": test,
        "result": latest_result,
        "user_answers": user_answers,
        # Здесь будет логика для вывода сводной таблицы
    }

    return render(request, "form_application_app/fa_result.html", context)


# --- Мои результаты ---


@login_required
def my_results(request):
    """Отображает список всех результатов пользователя."""
    results = (
        TestResult.objects.filter(respondent=request.user)
        .select_related("test")
        .order_by("-created_at")
    )
    return render(request, "form_application_app/my_results.html", {"results": results})


@login_required
def my_result_detail(request, pk):
    """Отображает детали конкретного результата пользователя."""
    result = get_object_or_404(TestResult, pk=pk, respondent=request.user)
    user_answers = result.user_answers.select_related(
        "question",
        "selected_option",
    ).all()
    context = {
        "result": result,
        "user_answers": user_answers,
    }
    return render(request, "form_application_app/my_result_detail.html", context)
