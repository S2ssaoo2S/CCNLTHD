from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


# ==========================================
# 1. USERS & ROLES
# ==========================================

class User(AbstractUser):
    """
    Custom User model extending Django's AbstractUser to include specific roles
    and profile information for the learning management system.
    """

    class Role(models.TextChoices):
        STUDENT = 'STUDENT', _('Student')
        INSTRUCTOR = 'INSTRUCTOR', _('Instructor')
        ADMIN = 'ADMIN', _('Admin')

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    learning_goal = models.TextField(blank=True, null=True)
    current_level = models.CharField(max_length=50, blank=True, null=True)

    def __str__(self):
        return f"{self.username} - {self.role}"


# ==========================================
# 2. CORE LEARNING MATERIALS (SUBJECTS, TOPICS, MATERIALS)
# ==========================================

class Subject(models.Model):
    """
    Represents a course or subject. Can be free or paid.
    """
    title = models.CharField(max_length=255)
    description = models.TextField()
    instructor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='teaching_subjects')
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class Topic(models.Model):
    """
    Categories/Topics within a specific subject.
    """
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='topics')
    title = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.subject.title} - {self.title}"


class Material(models.Model):
    """
    Digital learning materials uploaded by instructors or admins.
    """

    class MaterialType(models.TextChoices):
        DOCUMENT = 'DOC', _('Document/Textbook')
        SLIDE = 'SLIDE', _('Presentation Slide')
        VIDEO = 'VIDEO', _('Video Lecture')
        REFERENCE = 'REF', _('Reference Link/Resource')

    class DifficultyLevel(models.TextChoices):
        BEGINNER = 'BEGINNER', _('Beginner')
        INTERMEDIATE = 'INTERMEDIATE', _('Intermediate')
        ADVANCED = 'ADVANCED', _('Advanced')

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='materials')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    material_type = models.CharField(max_length=10, choices=MaterialType.choices)
    difficulty_level = models.CharField(max_length=15, choices=DifficultyLevel.choices,
                                        default=DifficultyLevel.BEGINNER)

    file = models.FileField(upload_to='materials/files/', blank=True, null=True)
    url_link = models.URLField(blank=True, null=True)

    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='uploaded_materials')
    tags = models.CharField(max_length=255, help_text="Comma separated keywords for search")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


# ==========================================
# 3. INTERACTION & COMMUNICATION
# ==========================================

class Discussion(models.Model):
    """
    For forum posts, Q&A on materials, and general class discussions.
    Supports threading via parent_discussion field.
    """
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='discussions', null=True, blank=True)
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='comments', null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='discussions')

    content = models.TextField()
    parent_discussion = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True,
                                          related_name='replies')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.user.username} on {self.created_at}"


class Note(models.Model):
    """
    Private notes created by students on specific materials.
    """
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='personal_notes')
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='notes')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


# ==========================================
# 4. PROGRESS & ASSESSMENT
# ==========================================

class Enrollment(models.Model):
    """
    Links a student to a subject/course and tracks overall progress.
    """
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enrollments')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    completion_percentage = models.FloatField(default=0.0)
    total_study_hours = models.FloatField(default=0.0)

    class Meta:
        unique_together = ('student', 'subject')

    def __str__(self):
        return f"{self.student.username} - {self.subject.title}"


class MaterialInteractionHistory(models.Model):
    """
    Tracks which materials a student has viewed to calculate progress.
    """
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name='material_history')
    material = models.ForeignKey(Material, on_delete=models.CASCADE)
    viewed_at = models.DateTimeField(auto_now_add=True)
    time_spent_seconds = models.PositiveIntegerField(default=0)


class Quiz(models.Model):
    """
    Online quizzes/tests associated with a subject or topic.
    """
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='quizzes')
    title = models.CharField(max_length=255)
    description = models.TextField()
    total_marks = models.PositiveIntegerField()

    def __str__(self):
        return self.title


class QuizResult(models.Model):
    """
    Stores the auto-graded result and system analysis for a student's quiz.
    """
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='quiz_results')
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='results')
    score = models.FloatField()

    # AI or System generated analysis based on answers
    strengths_analysis = models.TextField(blank=True, null=True)
    weaknesses_analysis = models.TextField(blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)


# ==========================================
# 5. PAYMENTS & TRANSACTIONS
# ==========================================

class Transaction(models.Model):
    """
    Records payments for premium/paid subjects.
    """

    class PaymentMethod(models.TextChoices):
        CREDIT_CARD = 'CC', _('Credit Card')
        PAYPAL = 'PAYPAL', _('PayPal')
        BANK_TRANSFER = 'BANK', _('Bank Transfer')
        E_WALLET = 'WALLET', _('E-Wallet')

    class Status(models.TextChoices):
        PENDING = 'PENDING', _('Pending')
        COMPLETED = 'COMPLETED', _('Completed')
        FAILED = 'FAILED', _('Failed')

    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='transactions')
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    transaction_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.transaction_id} - {self.status}"


# ==========================================
# 6. AI LEARNING PATH (EXTENSION)
# ==========================================

class LearningPath(models.Model):
    """
    Personalized learning paths recommended by AI or customized by the user.
    """
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='learning_paths')
    title = models.CharField(max_length=255)
    description = models.TextField()
    is_ai_generated = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class LearningPathItem(models.Model):
    """
    Specific milestones (materials or full courses) within a learning path.
    """
    path = models.ForeignKey(LearningPath, on_delete=models.CASCADE, related_name='items')
    material = models.ForeignKey(Material, on_delete=models.CASCADE, null=True, blank=True)
    recommended_subject = models.ForeignKey(Subject, on_delete=models.CASCADE, null=True, blank=True)
    order = models.PositiveIntegerField()
    is_completed = models.BooleanField(default=False)

    class Meta:
        ordering = ['order']