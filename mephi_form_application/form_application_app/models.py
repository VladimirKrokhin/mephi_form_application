from django.conf import settings
from django.db import models

# --- Базовая модель ---


class BaseModel(models.Model):
    """
    Абстрактная базовая модель.
    Добавляет created_at и modified_at во все таблицы.
    """

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    modified_at = models.DateTimeField(auto_now=True, verbose_name="Дата изменения")

    class Meta:
        abstract = True


# --- Модели контента (Тесты и Вопросы) ---


class Test(BaseModel):
    """Модель теста."""

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="authored_tests",
        verbose_name="Автор",
    )
    title = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        verbose_name="Название",
    )
    description = models.TextField(blank=True, verbose_name="Описание")

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        verbose_name = "Тест"
        verbose_name_plural = "Тесты"

    def __str__(self):
        return self.title


class Question(BaseModel):
    """Модель вопроса."""

    test = models.ForeignKey(
        Test,
        on_delete=models.CASCADE,
        related_name="questions",
        verbose_name="Тест",
    )
    text = models.TextField(verbose_name="Текст вопроса")

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"

    def __str__(self):
        # Ограничиваем длину текста в админке для красоты
        return f"{self.text[:50]}..."


class QuestionOption(BaseModel):
    """Модель варианта ответа."""

    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="options",  # Изменил на options для краткости
        verbose_name="Вопрос",
    )
    text = models.CharField(max_length=255, verbose_name="Текст ответа")
    is_correct = models.BooleanField(default=False, verbose_name="Правильный?")

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        verbose_name = "Вариант ответа"
        verbose_name_plural = "Варианты ответов"
        order_with_respect_to = "question"

    def __str__(self):
        return f"{self.text} ({'Верно' if self.is_correct else 'Неверно'})"


# --- Модели прохождения (Результаты) ---


class TestResult(BaseModel):
    """
    Результат прохождения теста пользователем.
    """

    respondent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="test_results",
        verbose_name="Пользователь",
    )
    test = models.ForeignKey(
        Test,
        on_delete=models.CASCADE,
        related_name="results",
        verbose_name="Тест",
    )

    # Статистика (заполняется при завершении)
    score = models.PositiveIntegerField(default=0, verbose_name="Баллы")
    total_questions = models.PositiveIntegerField(
        default=0,
        verbose_name="Всего вопросов",  # noqa: RUF001
    )
    percentage = models.FloatField(default=0.0, verbose_name="Процент")

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        verbose_name = "Результат теста"
        verbose_name_plural = "Результаты тестов"
        ordering = ["-created_at"]  # Свежие результаты сверху

    def __str__(self):
        return f"{self.respondent.username} - {self.test.title}: {self.percentage}%"


class UserAnswer(BaseModel):
    """
    Конкретный ответ пользователя на вопрос в рамках прохождения.
    Нужен для формирования сводной таблицы в конце.
    """

    test_result = models.ForeignKey(
        TestResult,
        on_delete=models.CASCADE,
        related_name="user_answers",
    )
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(
        QuestionOption,
        on_delete=models.CASCADE,
        verbose_name="Выбранный вариант",
    )
    is_correct = models.BooleanField(default=False, verbose_name="Был ли ответ верен")

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        verbose_name = "Ответ пользователя"
        verbose_name_plural = "Ответы пользователей"

    def __str__(self):
        return f"Ответ на: {self.question.text[:20]}"
