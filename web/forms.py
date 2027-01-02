
"""Formularios para gestionar y validar los datos del inventario."""

from decimal import Decimal, ROUND_HALF_UP

from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory

from .models import (
    Product,
    Provider,
    Location,
    Stock,
    Movement,
    MovementLine,
)


class ProductForm(forms.ModelForm):
    """Formulario para crear y editar productos."""

    class Meta:
        """Define los campos y widgets del formulario de productos."""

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
        """Calcula y valida los precios y porcentajes del producto."""
        cleaned_data = super().clean()

        cost = cleaned_data.get("cost_price")
        margin = cleaned_data.get("margin_over_cost")
        sale = cleaned_data.get("sale_price")

        if cost is None:
            return cleaned_data

        if sale is None and margin is not None:
            sale = cost * (
                Decimal("1") + margin / Decimal("100")
            )

            sale = sale.quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

            cleaned_data["sale_price"] = sale

        if sale is not None:
            if cost <= 0:
                self.add_error(
                    "cost_price",
                    "El coste debe ser superior a 0 para calcular los porcentajes.",
                )
                return cleaned_data

            if sale <= 0:
                self.add_error(
                    "sale_price",
                    "El precio de venta debe ser superior a 0.",
                )
                return cleaned_data

            margin = ((sale - cost) / cost) * Decimal("100")
            profitability = ((sale - cost) / sale) * Decimal("100")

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
        """Guarda el producto y su porcentaje de rentabilidad."""
        product = super().save(commit=False)

        product.profitability = self.cleaned_data.get("profitability")

        if commit:
            product.save()
            self.save_m2m()

        return product


class ProductDeleteForm(forms.Form):
    """Formulario para confirmar la eliminación de un producto."""

    confirmation = forms.CharField(
        label="Descripción del producto",
        widget=forms.TextInput(attrs={
            "class": "form-field__input",
            "placeholder": "Escribe la descripción del producto",
            "autocomplete": "off",
            "spellcheck": "false",
        }),
    )

    def __init__(self, *args, product, **kwargs):
        """Inicializa el formulario con el producto que se eliminará."""
        self.product = product
        super().__init__(*args, **kwargs)

    def clean_confirmation(self):
        """Comprueba que la descripción introducida coincide con el producto."""
        confirmation = self.cleaned_data["confirmation"].strip()

        if confirmation != self.product.description:
            raise forms.ValidationError(
                "La descripción introducida no coincide con la del producto."
            )

        return confirmation


class ProviderForm(forms.ModelForm):
    """Formulario para crear y editar proveedores."""

    class Meta:
        """Define los campos y widgets del formulario de proveedores."""

        model = Provider
        fields = [
            "code_factusol",
            "name",
        ]
        labels = {
            "code_factusol": "Código de Factusol",
            "name": "Nombre",
        }
        widgets = {
            "code_factusol": forms.TextInput(attrs={
                "class": "form-field__input",
                "placeholder": "Código de Factusol",
            }),
            "name": forms.TextInput(attrs={
                "class": "form-field__input",
                "placeholder": "Nombre del proveedor",
            }),
        }


class ProviderDeleteForm(forms.Form):
    """Formulario para confirmar la eliminación de un proveedor."""

    confirmation = forms.CharField(
        label="Nombre del proveedor",
        widget=forms.TextInput(attrs={
            "class": "form-field__input",
            "placeholder": "Escribe el nombre del proveedor",
            "autocomplete": "off",
            "spellcheck": "false",
        }),
    )

    def __init__(self, *args, provider, **kwargs):
        """Inicializa el formulario con el proveedor que se eliminará."""
        self.provider = provider
        super().__init__(*args, **kwargs)

    def clean_confirmation(self):
        """Comprueba que el nombre introducido coincide con el proveedor."""
        confirmation = self.cleaned_data["confirmation"].strip()

        if confirmation != self.provider.name:
            raise forms.ValidationError(
                "El nombre introducido no coincide con el del proveedor."
            )

        return confirmation


class LocationForm(forms.ModelForm):
    """Formulario para crear y editar localizaciones."""

    class Meta:
        """Define los campos y widgets del formulario de localizaciones."""

        model = Location
        fields = ["code", "description", "parent"]
        labels = {
            "code": "Código",
            "description": "Descripción",
            "parent": "Localización padre",
        }
        widgets = {
            "code": forms.TextInput(attrs={
                "class": "form-field__input",
                "placeholder": "Código de la localización",
            }),
            "description": forms.TextInput(attrs={
                "class": "form-field__input",
                "placeholder": "Descripción de la localización",
            }),
            "parent": forms.Select(attrs={
                "class": "form-field__select",
            }),
        }

    def __init__(self, *args, **kwargs):
        """Configura las localizaciones padre disponibles para el formulario."""
        super().__init__(*args, **kwargs)

        self.fields["parent"].queryset = Location.objects.order_by("code")

        if self.instance.pk:
            excluded_ids = {self.instance.pk}
            pending_ids = [self.instance.pk]

            while pending_ids:
                children = list(
                    Location.objects.filter(
                        parent_id__in=pending_ids
                    ).values_list("pk", flat=True)
                )

                new_ids = set(children) - excluded_ids
                excluded_ids.update(new_ids)
                pending_ids = list(new_ids)

            self.fields["parent"].queryset = (
                self.fields["parent"].queryset.exclude(
                    pk__in=excluded_ids
                )
            )


class LocationDeleteForm(forms.Form):
    """Formulario para confirmar la eliminación de una localización."""

    confirmation = forms.CharField(
        label="Descripción de la localización",
        widget=forms.TextInput(attrs={
            "class": "form-field__input",
            "placeholder": "Escribe la descripción de la localización",
            "autocomplete": "off",
            "spellcheck": "false",
        }),
    )

    def __init__(self, *args, location, **kwargs):
        """Inicializa el formulario con la localización que se eliminará."""
        self.location = location
        super().__init__(*args, **kwargs)

    def clean_confirmation(self):
        """Comprueba que la descripción introducida coincide con la localización."""
        confirmation = self.cleaned_data["confirmation"].strip()

        if confirmation != self.location.description:
            raise forms.ValidationError(
                "La descripción introducida no coincide con la de la localización."
            )

        return confirmation


class StockForm(forms.ModelForm):
    """Formulario para crear y editar existencias."""

    class Meta:
        """Define los campos y widgets del formulario de existencias."""

        model = Stock
        fields = [
            "product",
            "location",
            "quantity",
            "minimum_quantity",
            "date_last_count",
        ]
        labels = {
            "product": "Producto",
            "location": "Localización",
            "quantity": "Cantidad",
            "minimum_quantity": "Stock mínimo",
            "date_last_count": "Fecha del último recuento",
        }
        widgets = {
            "product": forms.Select(attrs={
                "class": "form-field__select",
            }),
            "location": forms.Select(attrs={
                "class": "form-field__select",
            }),
            "quantity": forms.NumberInput(attrs={
                "class": "form-field__input",
                "placeholder": "0",
                "min": "0",
                "step": "1",
            }),
            "minimum_quantity": forms.NumberInput(attrs={
                "class": "form-field__input",
                "placeholder": "0",
                "min": "0",
                "step": "1",
            }),
            "date_last_count": forms.DateInput(attrs={
                "class": "form-field__input",
                "type": "date",
            }),
        }

    def __init__(self, *args, **kwargs):
        """Configura las localizaciones finales y agrupa sus opciones."""
        super().__init__(*args, **kwargs)

        locations = (
            Location.objects
            .filter(children__isnull=True)
            .select_related("parent")
            .order_by("parent__code", "code")
        )

        self.fields["location"].queryset = locations

        grouped_locations = {}

        for location in locations:
            if location.parent:
                group_label = (
                    f"{location.parent.code} — "
                    f"{location.parent.description}"
                )
            else:
                group_label = "Ubicaciones independientes"

            grouped_locations.setdefault(group_label, []).append(
                (location.pk, f"{location.code} — {location.description}")
            )

        choices = [("", "Selecciona una localización")]

        choices.extend(
            (group_label, options)
            for group_label, options in grouped_locations.items()
        )

        self.fields["location"].choices = choices
        self.fields["location"].widget.attrs.update({
            "class": "location-picker__native",
            "aria-label": "Localización",
        })


class StockDeleteForm(forms.Form):
    """Formulario para confirmar la eliminación de existencias."""

    confirmation = forms.CharField(
        label="Producto y localización",
        widget=forms.TextInput(attrs={
            "class": "form-field__input",
            "placeholder": "Código del producto - Código de la localización",
            "autocomplete": "off",
            "spellcheck": "false",
        }),
    )

    def __init__(self, *args, stock, **kwargs):
        """Inicializa el formulario con el registro de stock que se eliminará."""
        self.stock = stock
        super().__init__(*args, **kwargs)

    def clean_confirmation(self):
        """Comprueba que los códigos introducidos identifican el registro de stock."""
        confirmation = self.cleaned_data["confirmation"].strip()
        expected = (
            f"{self.stock.product.code} - "
            f"{self.stock.location.code}"
        )

        if confirmation != expected:
            raise forms.ValidationError(
                "Los códigos introducidos no coinciden con el registro de stock."
            )

        return confirmation


class MovementForm(forms.ModelForm):
    """Formulario para crear la cabecera de un movimiento."""

    class Meta:
        """Define los campos y widgets del formulario de movimientos."""

        model = Movement
        fields = [
            "movement_type",
            "notes",
        ]
        labels = {
            "movement_type": "Tipo de movimiento",
            "notes": "Observaciones",
        }
        widgets = {
            "movement_type": forms.Select(attrs={
                "class": "form-field__select",
            }),
            "notes": forms.Textarea(attrs={
                "class": "form-field__input",
                "rows": 3,
                "placeholder": "Observaciones (opcional)",
            }),
        }


class MovementLineForm(forms.ModelForm):
    """Formulario para introducir una línea de movimiento."""

    def __init__(self, *args, movement_type=None, **kwargs):
        """Configura los campos según el tipo de movimiento."""
        super().__init__(*args, **kwargs)

        self.movement_type = movement_type

        self.fields["product"].queryset = Product.objects.order_by("code")

        locations = (
            Location.objects
            .filter(children__isnull=True)
            .select_related("parent")
            .order_by("parent__code", "code")
        )

        for field_name in ("origin", "destination", "location"):
            self.fields[field_name].queryset = locations

            self.fields[field_name].widget.attrs.update({
                "class": "location-picker__native",
            })

        grouped_locations = {}

        for location in locations:
            if location.parent:
                group_label = (
                    f"{location.parent.code} — "
                    f"{location.parent.description}"
                )
            else:
                group_label = "Ubicaciones independientes"

            grouped_locations.setdefault(group_label, []).append(
                (
                    location.pk,
                    f"{location.code} — {location.description}",
                )
            )

        choices = [("", "Selecciona una localización")]

        choices.extend(
            (group_label, options)
            for group_label, options in grouped_locations.items()
        )

        for field_name in ("origin", "destination", "location"):
            self.fields[field_name].choices = choices

        if movement_type == Movement.Type.ENTRY:
            self.fields["destination"].required = True

        elif movement_type == Movement.Type.EXIT:
            self.fields["origin"].required = True

        elif movement_type == Movement.Type.TRANSFER:
            self.fields["origin"].required = True
            self.fields["destination"].required = True

        elif movement_type == Movement.Type.ADJUSTMENT:
            self.fields["location"].required = True
            self.fields["adjustment_direction"].required = True

    class Meta:
        """Define los campos y widgets de las líneas de movimiento."""

        model = MovementLine
        fields = [
            "product",
            "quantity",
            "origin",
            "destination",
            "location",
            "adjustment_direction",
        ]
        labels = {
            "product": "Producto",
            "quantity": "Cantidad",
            "origin": "Localización de origen",
            "destination": "Localización de destino",
            "location": "Localización",
            "adjustment_direction": "Dirección del ajuste",
        }
        widgets = {
            "product": forms.Select(attrs={
                "class": "form-field__select",
            }),
            "quantity": forms.NumberInput(attrs={
                "class": "form-field__input",
                "min": "1",
                "step": "1",
                "placeholder": "Cantidad",
            }),
            "origin": forms.Select(),
            "destination": forms.Select(),
            "location": forms.Select(),
            "adjustment_direction": forms.Select(attrs={
                "class": "form-field__select",
            }),
        }

    def clean_origin(self):
        """Comprueba que el producto tenga existencias en la localización de origen."""
        origin = self.cleaned_data.get("origin")
        product = self.cleaned_data.get("product")

        if (
            origin
            and product
            and self.movement_type in (
                Movement.Type.EXIT,
                Movement.Type.TRANSFER,
            )
        ):
            has_stock = Stock.objects.filter(
                product=product,
                location=origin,
                quantity__gt=0,
            ).exists()

            if not has_stock:
                raise forms.ValidationError(
                    "Este producto no tiene existencias en la localización seleccionada."
                )

        return origin


class MovementLineFormSet(BaseInlineFormSet):
    """Gestiona y valida el conjunto de líneas de un movimiento."""

    def get_form_kwargs(self, index):
        """Añade el tipo de movimiento a los argumentos de cada formulario."""
        kwargs = super().get_form_kwargs(index)
        kwargs["movement_type"] = self.instance.movement_type
        return kwargs

    def clean(self):
        """Comprueba que el movimiento incluya al menos un producto."""
        super().clean()

        if any(self.errors):
            return

        has_product = any(
            form.cleaned_data.get("product")
            for form in self.forms
            if form.cleaned_data
            and not self._should_delete_form(form)
        )

        if not has_product:
            raise forms.ValidationError(
                "El movimiento debe contener al menos un producto."
            )


MovementLineFormSet = inlineformset_factory(
    Movement,
    MovementLine,
    form=MovementLineForm,
    formset=MovementLineFormSet,
    extra=1,
    can_delete=True,
)
