from django.contrib import admin
from nested_admin.nested import NestedModelAdmin
from nested_admin.nested import NestedStackedInline
from nested_admin.nested import NestedTabularInline

from .models import Question
from .models import QuestionOption
from .models import Test
from .models import TestResult
from .models import UserAnswer

# --- Настройка создания теста (Контентная часть) ---


# Варианты ответа (QuestionOption) внутри Вопроса (Question)
class QuestionOptionInline(NestedTabularInline):
    """Отображает варианты ответа в табличном виде."""

    model = QuestionOption
    extra = 4  # Количество пустых полей для новых вариантов
    fields = ("text", "is_correct")
    verbose_name = "Вариант ответа"
    verbose_name_plural = "Варианты ответов"


# Вопросы (Question) внутри Теста (Test)
class QuestionInline(NestedStackedInline):
    """Отображает вопросы в блочном виде."""

    model = Question
    extra = 1  # Количество пустых полей для новых вопросов
    inlines = [QuestionOptionInline]  # Встраиваем варианты ответа внутрь вопроса
    verbose_name = "Вопрос"
    verbose_name_plural = "Вопросы"


@admin.register(Test)
class TestAdmin(NestedModelAdmin):
    """Настройка админки для модели Test."""

    list_display = ("title", "author", "created_at", "questions_count")
    search_fields = ("title", "description")
    list_filter = ("author", "created_at")
    inlines = [QuestionInline]

    # Поля, которые будут показываться в форме
    fields = ("title", "description", "author")

    # Автоматически устанавливаем автора теста (текущего пользователя)
    def save_model(self, request, obj, form, change):
        if not obj.pk:
            # Автор устанавливается только при первом сохранении
            obj.author = request.user
        super().save_model(request, obj, form, change)

    # Запрещаем ручное изменение поля 'author' после создания
    def get_readonly_fields(self, request, obj=None):
        if obj:  # Если объект уже существует
            return (*self.readonly_fields, "author")
        return self.readonly_fields

    # Добавляем счетчик вопросов для list_display
    @admin.display(
        description="Вопросов",
    )
    def questions_count(self, obj):
        return obj.questions.count()

    # Ограничиваем создание тестов только пользователями из группы "TestCreators"
    def has_add_permission(self, request):
        return bool(request.user.groups.filter(name="TestCreators").exists())

    # Ограничиваем изменение только своих тестов (кроме superuser)
    def has_change_permission(self, request, obj=None):
        if obj and obj.author != request.user and not request.user.is_superuser:
            return False
        return super().has_change_permission(request, obj)

    # Ограничиваем удаление только своих тестов (кроме superuser)
    def has_delete_permission(self, request, obj=None):
        if obj and obj.author != request.user and not request.user.is_superuser:
            return False
        return super().has_delete_permission(request, obj)

    # Ограничиваем просмотр только своими тестами (кроме superuser)
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(author=request.user)


# --- Настройка просмотра результатов (Результативная часть) ---


# Ответы пользователя (UserAnswer) внутри Результата (TestResult)
class UserAnswerInline(admin.TabularInline):
    """Показывает, как пользователь ответил на каждый вопрос."""

    model = UserAnswer
    # Поля только для чтения
    readonly_fields = ("question", "selected_option", "is_correct")
    can_delete = False
    max_num = 0  # Нельзя добавлять/удалять, только просматривать
    verbose_name = "Ответ"
    verbose_name_plural = "Ответы пользователя"


@admin.register(TestResult)
class TestResultAdmin(admin.ModelAdmin):
    """Настройка админки для модели TestResult."""

    list_display = ("respondent", "test", "score", "percentage", "created_at")
    list_filter = ("test", "created_at")
    search_fields = ("respondent__username", "test__title")

    # Все поля результатов должны быть только для чтения,  # noqa: RUF003
    # так как они формируются автоматически  # noqa: RUF003, RUF100
    readonly_fields = (
        "respondent",
        "test",
        "score",
        "total_questions",
        "percentage",
        "created_at",
        "modified_at",
    )

    inlines = [UserAnswerInline]

    # Запрещаем создание и изменение результатов через админку
    def has_add_permission(self, request):
        return False

    # Запрещаем удаление, чтобы сохранить историю прохождений
    def has_delete_permission(self, request, obj=None):
        return False


# --- Регистрация отдельных моделей (Для удобства отладки) ---


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "test", "created_at")
    list_filter = ("test",)
    search_fields = ("text",)
    inlines = [QuestionOptionInline]  # Option Inline внутри просмотра Question


@admin.register(QuestionOption)
class QuestionOptionAdmin(admin.ModelAdmin):
    list_display = ("text", "question", "is_correct")
    list_filter = ("question__test", "is_correct")
    search_fields = ("text",)


@admin.register(UserAnswer)
class UserAnswerAdmin(admin.ModelAdmin):
    list_display = ("test_result", "question", "selected_option", "is_correct")
    list_filter = ("test_result__test", "is_correct")
    readonly_fields = (
        "test_result",
        "question",
        "selected_option",
        "is_correct",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
