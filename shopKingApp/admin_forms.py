from django import forms

from .models import Category, Product


class CategoryAdminForm(forms.ModelForm):
  class Meta:
    model = Category
    fields = '__all__'

class ProductAdminForm(forms.ModelForm):
  image = forms.ImageField(label="Image principale", required=False)

  class Meta:
    model = Product
    exclude = ['display_image']
