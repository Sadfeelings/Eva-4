from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from datetime import date
from django.db import models
from django.conf import settings  # Para usar settings.AUTH_USER_MODEL


class Category(models.Model):
    # Relación con el usuario que creó la categoría
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='categories'
    )

    # Nombre descriptivo de la categoría (e.g., "Alquiler", "Comida", "Ingreso por Salario")
    name = models.CharField(max_length=100)

    # Tipo de categoría: Ingreso (I) o Gasto (E - Expense)
    TYPE_CHOICES = [
        ('I', 'Ingreso'),
        ('E', 'Gasto'),
    ]
    type = models.CharField(
        max_length=1,
        choices=TYPE_CHOICES
    )

    class Meta:
        # Asegura que un usuario no tenga dos categorías con el mismo nombre y tipo
        unique_together = ('user', 'name', 'type')
        verbose_name_plural = "Categories"

    def __str__(self):
        return f"[{self.get_type_display()}] {self.name}"


class Transaction(models.Model):
    # Relación con el usuario propietario de la transacción
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='transactions'
    )

    # Relación con la categoría (un gasto debe tener una categoría)
    category = models.ForeignKey(
        Category,
        # Si se borra la categoría, la transacción queda sin categoría
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions'
    )

    # Monto de la transacción (DecimalField es mejor para dinero)
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Usar valor positivo. La Categoría define si es Ingreso o Gasto."
    )

    # Breve descripción de la transacción
    description = models.CharField(max_length=255, blank=True)

    # Fecha en que ocurrió la transacción
    date = models.DateField()

    # Fecha y hora de creación del registro
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']  # Ordenar por fecha descendente

    def __str__(self):
        return f"{self.date} - {self.description[:50]} - {self.amount}"


# ... (Importaciones anteriores)


class Budget(models.Model):
    # ... (Otros campos)

    month = models.PositiveSmallIntegerField(
        help_text="Mes (1-12)",
        validators=[MinValueValidator(1), MaxValueValidator(12)]
    )
    year = models.PositiveSmallIntegerField(
        help_text="Año (e.g., 2023)",
        # Asumiendo un límite inferior razonable
        validators=[MinValueValidator(2020)]
    )
    limit_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )

    def clean(self):
        # Validación: El presupuesto solo puede ser para categorías de Gasto ('E')
        if self.category.type == 'I':
            raise ValidationError(
                {'category': "Un presupuesto solo puede aplicarse a categorías de tipo 'Gasto'."}
            )

    def save(self, *args, **kwargs):
        self.full_clean()  # Ejecuta las validaciones de clean() antes de guardar
        super().save(*args, **kwargs)


def validate_age_limit(value):
    """Valida que la fecha de nacimiento indique que el usuario tiene al menos 18 años."""
    today = date.today()
    # Calcula la fecha 18 años atrás
    required_age_date = today.replace(year=today.year - 18)

    if value > required_age_date:
        from django.core.exceptions import ValidationError
        raise ValidationError('Debes ser mayor de 18 años para registrarte.')


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    date_of_birth = models.DateField(
        null=True,
        blank=True,
        validators=[validate_age_limit],  # Aplicamos la validación aquí
        help_text="Fecha de nacimiento para validar la mayoría de edad.")
    # ... otros campos del perfil
