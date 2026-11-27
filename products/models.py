from django.db import models
from django.utils.text import slugify


def make_unique_slug(model, text):
    """Turn a name like 'Red Mug' into 'red-mug', and add -2, -3 if it is taken."""
    base = slugify(text)
    slug = base
    number = 2
    while model.objects.filter(slug=slug).exists():
        slug = f"{base}-{number}"
        number += 1
    return slug


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_unique_slug(Category, self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="products/", blank=True, null=True)

    # What the customer pays you.
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)

    # Dropshipping details (customers never see these).
    supplier_name = models.CharField(max_length=150, blank=True)
    supplier_url = models.URLField(blank=True)
    supplier_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Turn off if your supplier runs out. You keep no stock yourself.
    is_available = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_unique_slug(Product, self.name)
        super().save(*args, **kwargs)

    @property
    def profit(self):
        return self.selling_price - self.supplier_cost

    def __str__(self):
        return self.name