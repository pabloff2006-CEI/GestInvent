from decimal import Decimal, ROUND_HALF_UP

from django import forms

from .models import Product


class ProductForm(forms.ModelForm):

    class Meta:
        model = Product
        fields = [
            "code",
            "reference_provider",
            "description",
            "provider",
            "cost_price",
            "margin_over_cost",
            "sale_price",
        ]

        widgets = {
            "code": forms.TextInput(attrs={
                "class": "form-field__input",
                "placeholder": "Código del producto",
            }),
            "reference_provider": forms.TextInput(attrs={
                "class": "form-field__input",
                "placeholder": "Referencia del proveedor",
            }),
            "description": forms.TextInput(attrs={
                "class": "form-field__input",
                "placeholder": "Descripción del producto",
            }),
            "provider": forms.Select(attrs={
                "class": "form-field__select",
            }),
            "cost_price": forms.NumberInput(attrs={
                "class": "form-field__input",
                "placeholder": "0,00",
                "step": "0.01",
                "min": "0",
            }),
            "margin_over_cost": forms.NumberInput(attrs={
                "class": "form-field__input",
                "placeholder": "0,00",
                "step": "0.01",
            }),
            "sale_price": forms.NumberInput(attrs={
                "class": "form-field__input",
                "placeholder": "0,00",
                "step": "0.01",
                "min": "0",
            }),
        }


        def clean(self):
            cleaned_data = super().clean()

            cost = cleaned_data.get("cost_price")
            margin = cleaned_data.get("margin_over_cost")
            sale = cleaned_data.get("sale_price")

            if cost is None:
                return cleaned_data

            if sale is None and margin is not None:
                sale = cost * (Decimal("1") + margin / Decimal ("100"))

                cleaned_data["sale_price"] = sale.quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP,
                )

            if sale is not None:
                if cost == 0:
                    self.add_error(
                        "cost_price",
                        "El coste debe ser superior a 0 para calcular los porcentajes",
                    )
                    return cleaned_data

            if sale <= 0:
                self.add_error(
                    "sale_price",
                    "El precio de venta debe ser superior a 0",
                )
                return cleaned_data

            margin = ((sale - cost) / cost) * Decimal("100")
            profitability = ((sale - cost) / cost * Decimal("100"))

            cleaned_data["margin_over_cost"] = margin.quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

            cleaned_data["profitability"] = profitability.quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

            return cleaned_data


        def save(self, commit=True):
            product = super().save(commit=False)

            product.profitability = self.cleaned_data.get("profitability")


            if commit:
                product.save()
                self.save_m2m()

            return product


class ProductDeleteForm(forms.Form):
    confirmation = forms.CharField(
        label="Descripción del producto",
        widget=forms.TextInput(
            attrs={
                "class": "form-field__input",
                "placeholder": "Escribe la descripción del producto",
                "autocomplete": "off",
                "spellcheck": "false",
            }
        ),
    )

    def __init__(self, *args, product, **kwargs):
        self.product = product
        super().__init__(*args, **kwargs)


    def clean_confirmation(self):
        confirmation = self.cleaned_data["confirmation"].strip()

        if confirmation != self.product.description:
            raise forms.ValidationError(
                "La descripción introducida no coincide con la del producto."
            )

        return confirmation