from django import forms

from .models import Category, Product


class CategoryAdminForm(forms.ModelForm):
  class Meta:
    model = Category
    fields = '__all__'

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    self.fields['name'].required = True