from modeltranslation.translator import register, TranslationOptions
from .models import Category, Product
from simple_history import register as history_register

@register(Category)
class CategoryTranslationOptions(TranslationOptions):
    fields = ('name',)


@register(Product)
class ProductTranslationOptions(TranslationOptions):
    fields = ('name',)


history_register(Category)
history_register(Product)