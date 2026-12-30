"""Django forms for the interactive quote editor."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from company.models import Company
from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.forms import BaseInlineFormSet, inlineformset_factory
from django.utils import timezone
from part.models import Part

from .models import Quote, QuoteLineItem
from .pricing import resolve_customer_price

DEFAULT_FORM_SETTINGS = {
    "customer": "DEFAULT_CUSTOMER",
    "attention": "DEFAULT_ATTENTION",
    "status": "DEFAULT_STATUS",
    "currency": "DEFAULT_CURRENCY",
    "subject": "DEFAULT_SUBJECT",
    "company_name": "COMPANY_NAME",
    "company_address": "COMPANY_ADDRESS",
    "company_phone": "COMPANY_PHONE",
    "intro_text": "INTRO_TEXT",
    "manufacturer": "DEFAULT_MANUFACTURER",
    "item_name": "DEFAULT_ITEM_NAME",
    "model_name": "DEFAULT_MODEL_NAME",
    "availability": "DEFAULT_AVAILABILITY",
    "currency_terms": "CURRENCY_TERMS",
    "availability_terms": "AVAILABILITY_TERMS",
    "validity_terms": "VALIDITY_TERMS",
    "sale_terms": "SALE_TERMS",
    "closing_text": "CLOSING_TEXT",
    "tax_note": "TAX_NOTE",
    "fob_note": "FOB_NOTE",
    "signatory_name": "SIGNATORY_NAME",
    "signatory_title": "SIGNATORY_TITLE",
    "show_totals": "DEFAULT_SHOW_TOTALS",
    "internal_notes": "DEFAULT_INTERNAL_NOTES",
    "sage_transaction_type": "DEFAULT_SAGE_TRANSACTION_TYPE",
    "sage_revenue_account": "DEFAULT_SAGE_REVENUE_ACCOUNT",
    "sage_tax_code": "DEFAULT_SAGE_TAX_CODE",
}


def _model_setting_pk(value):
    """Return a model-setting primary key across InvenTree versions."""

    return getattr(value, "pk", value) or None


class QuoteDefaultsForm(forms.Form):
    """Global new-quote defaults editable from the quote workspace."""

    customer = forms.ModelChoiceField(queryset=Company.objects.none(), required=False)
    attention = forms.CharField(required=False, max_length=255)
    status = forms.ChoiceField(choices=Quote.Status.choices, required=False)
    currency = forms.CharField(required=False, max_length=3)
    valid_days = forms.IntegerField(required=True, min_value=0, max_value=3650)
    subject = forms.CharField(required=False, max_length=255)
    company_name = forms.CharField(required=False, max_length=255)
    company_address = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}))
    company_phone = forms.CharField(required=False, max_length=255)
    intro_text = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}))
    manufacturer = forms.CharField(required=False, max_length=255)
    item_name = forms.CharField(required=False, max_length=255)
    model_name = forms.CharField(required=False, max_length=255)
    availability = forms.CharField(required=False, max_length=255)
    currency_terms = forms.CharField(required=False, max_length=255)
    availability_terms = forms.CharField(required=False, max_length=500)
    validity_terms = forms.CharField(required=False, max_length=255)
    sale_terms = forms.CharField(required=False, max_length=255)
    closing_text = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 4}))
    tax_note = forms.CharField(required=False, max_length=255)
    fob_note = forms.CharField(required=False, max_length=255)
    signatory_name = forms.CharField(required=False, max_length=255)
    signatory_title = forms.CharField(required=False, max_length=255)
    show_totals = forms.BooleanField(required=False)
    internal_notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))
    sage_transaction_type = forms.ChoiceField(
        choices=Quote.SageTransactionType.choices, required=True
    )
    sage_revenue_account = forms.CharField(required=False, max_length=32)
    sage_tax_code = forms.CharField(required=False, max_length=32)

    def __init__(self, *args, plugin, **kwargs):
        super().__init__(*args, **kwargs)
        self.plugin = plugin
        self.fields["customer"].queryset = Company.objects.filter(
            is_customer=True, active=True
        ).order_by("name")
        if not self.is_bound:
            initial = {
                name: plugin.get_setting(setting_key) or ""
                for name, setting_key in DEFAULT_FORM_SETTINGS.items()
            }
            initial["customer"] = _model_setting_pk(plugin.get_setting("DEFAULT_CUSTOMER"))
            initial["status"] = plugin.get_setting("DEFAULT_STATUS") or Quote.Status.DRAFT
            initial["currency"] = plugin.get_setting("DEFAULT_CURRENCY") or "CAD"
            initial["valid_days"] = plugin.get_setting("DEFAULT_VALID_DAYS") or 30
            initial["show_totals"] = bool(plugin.get_setting("DEFAULT_SHOW_TOTALS"))
            initial["sage_transaction_type"] = (
                plugin.get_setting("DEFAULT_SAGE_TRANSACTION_TYPE")
                or Quote.SageTransactionType.SALES_INVOICE
            )
            self.initial.update(initial)

    def clean_currency(self):
        return (self.cleaned_data.get("currency") or "CAD").upper()

    def save(self, user=None):
        """Persist every workspace default through SettingsMixin."""

        for name, setting_key in DEFAULT_FORM_SETTINGS.items():
            value = self.cleaned_data.get(name)
            if name == "customer":
                value = value.pk if value is not None else ""
            self.plugin.set_setting(setting_key, value, user=user)
        self.plugin.set_setting(
            "DEFAULT_VALID_DAYS", self.cleaned_data["valid_days"], user=user
        )


class QuoteForm(forms.ModelForm):
    """Quote header, template wording, status, and output options."""

    class Meta:
        model = Quote
        fields = [
            "customer",
            "attention",
            "issue_date",
            "valid_until",
            "status",
            "currency",
            "company_name",
            "company_address",
            "company_phone",
            "subject",
            "intro_text",
            "manufacturer",
            "item_name",
            "model_name",
            "availability",
            "currency_terms",
            "availability_terms",
            "validity_terms",
            "sale_terms",
            "closing_text",
            "tax_note",
            "fob_note",
            "signatory_name",
            "signatory_title",
            "show_totals",
            "internal_notes",
            "sage_customer_name",
            "sage_transaction_type",
            "sage_reference",
            "invoice_date",
            "ship_date",
            "sage_revenue_account",
            "sage_tax_code",
        ]
        widgets = {
            "issue_date": forms.DateInput(attrs={"type": "date"}),
            "valid_until": forms.DateInput(attrs={"type": "date"}),
            "company_address": forms.Textarea(attrs={"rows": 2}),
            "intro_text": forms.Textarea(attrs={"rows": 2}),
            "closing_text": forms.Textarea(attrs={"rows": 4}),
            "internal_notes": forms.Textarea(attrs={"rows": 3}),
            "invoice_date": forms.DateInput(attrs={"type": "date"}),
            "ship_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, plugin=None, initial_part=None, **kwargs):
        super().__init__(*args, **kwargs)
        customers = Company.objects.filter(is_customer=True).filter(Q(active=True))
        if self.instance.customer_id:
            customers = Company.objects.filter(is_customer=True).filter(
                Q(active=True) | Q(pk=self.instance.customer_id)
            )
        self.fields["customer"].queryset = customers.order_by("name")
        self.fields["customer"].required = True
        self.fields["currency"].widget.attrs.update({"maxlength": 3, "data-uppercase": "true"})
        self.fields["currency"].help_text = "Three-letter currency code, such as CAD or USD."
        self.fields["internal_notes"].help_text = "Private notes; never shown on the PDF."
        self.fields["show_totals"].help_text = (
            "Show a subtotal only when every priced line uses the quote currency."
        )

        for name, field in self.fields.items():
            field.required = name in {"customer", "issue_date"}

        if not self.is_bound and not self.instance.pk and plugin is not None:
            try:
                valid_days = int(plugin.get_setting("DEFAULT_VALID_DAYS") or 30)
            except (TypeError, ValueError):
                valid_days = 30
            issued = timezone.localdate()
            defaults = {
                "customer": _model_setting_pk(plugin.get_setting("DEFAULT_CUSTOMER")),
                "attention": plugin.get_setting("DEFAULT_ATTENTION") or "",
                "issue_date": issued,
                "valid_until": issued + timedelta(days=valid_days),
                "status": plugin.get_setting("DEFAULT_STATUS") or Quote.Status.DRAFT,
                "currency": plugin.get_setting("DEFAULT_CURRENCY") or "CAD",
                "company_name": plugin.get_setting("COMPANY_NAME") or "",
                "company_address": plugin.get_setting("COMPANY_ADDRESS") or "",
                "company_phone": plugin.get_setting("COMPANY_PHONE") or "",
                "subject": plugin.get_setting("DEFAULT_SUBJECT") or "",
                "intro_text": plugin.get_setting("INTRO_TEXT") or "",
                "manufacturer": plugin.get_setting("DEFAULT_MANUFACTURER") or "",
                "item_name": plugin.get_setting("DEFAULT_ITEM_NAME") or "",
                "model_name": plugin.get_setting("DEFAULT_MODEL_NAME") or "",
                "availability": plugin.get_setting("DEFAULT_AVAILABILITY") or "",
                "currency_terms": plugin.get_setting("CURRENCY_TERMS") or "",
                "availability_terms": plugin.get_setting("AVAILABILITY_TERMS") or "",
                "validity_terms": plugin.get_setting("VALIDITY_TERMS") or "",
                "sale_terms": plugin.get_setting("SALE_TERMS") or "",
                "closing_text": plugin.get_setting("CLOSING_TEXT") or "",
                "tax_note": plugin.get_setting("TAX_NOTE") or "",
                "fob_note": plugin.get_setting("FOB_NOTE") or "",
                "signatory_name": plugin.get_setting("SIGNATORY_NAME") or "",
                "signatory_title": plugin.get_setting("SIGNATORY_TITLE") or "",
                "show_totals": bool(plugin.get_setting("DEFAULT_SHOW_TOTALS")),
                "internal_notes": plugin.get_setting("DEFAULT_INTERNAL_NOTES") or "",
                "sage_transaction_type": (
                    plugin.get_setting("DEFAULT_SAGE_TRANSACTION_TYPE")
                    or Quote.SageTransactionType.SALES_INVOICE
                ),
                "sage_revenue_account": plugin.get_setting("DEFAULT_SAGE_REVENUE_ACCOUNT")
                or "",
                "sage_tax_code": plugin.get_setting("DEFAULT_SAGE_TAX_CODE") or "",
            }
            if initial_part is not None:
                defaults.update(
                    {
                        "subject": initial_part.description or initial_part.name,
                        "item_name": initial_part.name,
                    }
                )
            # ModelForm provides empty-string model defaults in ``self.initial``.
            # Those values take precedence over Field.initial, which previously
            # caused every optional default to appear blank in new quotes.
            self.initial.update(defaults)
        elif not self.is_bound and self.instance.pk and plugin is not None:
            if not self.instance.sage_revenue_account:
                self.initial["sage_revenue_account"] = (
                    plugin.get_setting("DEFAULT_SAGE_REVENUE_ACCOUNT") or ""
                )
            if not self.instance.sage_tax_code:
                self.initial["sage_tax_code"] = plugin.get_setting("DEFAULT_SAGE_TAX_CODE") or ""

    def clean_currency(self):
        return (self.cleaned_data.get("currency") or "CAD").upper()

    def clean(self):
        cleaned = super().clean()
        issued = cleaned.get("issue_date")
        valid_until = cleaned.get("valid_until")
        if issued and valid_until and valid_until < issued:
            self.add_error("valid_until", "Valid-until date cannot be before the issue date.")
        return cleaned


class QuoteLineItemForm(forms.ModelForm):
    """Line editor which can resolve or manually snapshot a unit price."""

    PRICE_MODES = (("auto", "Customer pricing"), ("manual", "Manual price"))
    price_mode = forms.ChoiceField(choices=PRICE_MODES, required=False, initial="auto")
    part_search = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "off",
                "placeholder": "Type at least 2 characters to search",
                "data-part-search": "",
            }
        ),
    )

    class Meta:
        model = QuoteLineItem
        fields = [
            "part",
            "quantity",
            "unit",
            "description",
            "part_number",
            "price_mode",
            "unit_price",
            "currency",
            "availability",
            "notes",
        ]
        widgets = {
            "quantity": forms.NumberInput(attrs={"min": 0, "step": "any"}),
            "unit_price": forms.NumberInput(attrs={"min": 0, "step": "any"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(
        self,
        *args,
        customer=None,
        quote_currency="CAD",
        previous_customer_id=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.customer = customer
        self.previous_customer_id = previous_customer_id
        self.saved_unit_price = self.instance.unit_price
        self.saved_currency = self.instance.currency
        self.quote_currency = (quote_currency or "CAD").upper()
        selected_part = self.initial.get("part") or self.instance.part
        selected_part_id = getattr(selected_part, "pk", selected_part) or self.instance.part_id
        parts = Part.objects.filter(active=True)
        if selected_part_id:
            parts = Part.objects.filter(Q(active=True) | Q(pk=selected_part_id))
        self.fields["part"].queryset = parts.order_by("name", "IPN")
        self.fields["part"].required = False
        self.fields["part"].widget = forms.HiddenInput()
        self.fields["part"].empty_label = "Custom line item / no InvenTree part"
        for field in self.fields.values():
            field.required = False
        if self.instance.pk:
            self.fields["price_mode"].initial = (
                "manual" if self.instance.manual_price else "auto"
            )
        self.fields["currency"].widget.attrs.update({"maxlength": 3, "data-uppercase": "true"})
        if selected_part_id and not hasattr(selected_part, "IPN"):
            selected_part = self.fields["part"].queryset.filter(pk=selected_part_id).first()
        if selected_part is not None and hasattr(selected_part, "IPN"):
            label = " - ".join(
                value
                for value in (selected_part.IPN, selected_part.name or selected_part.description)
                if value
            )
            self.initial.setdefault("part_search", label)

    def _keeps_saved_price(self) -> bool:
        """Return whether nothing that decides the price of a saved line changed."""

        return (
            self.instance.pk is not None
            and not self.instance.manual_price
            and self.saved_unit_price is not None
            and self.customer is not None
            and self.customer.pk == self.previous_customer_id
            and not {"part", "quantity", "unit_price"} & set(self.changed_data)
        )

    def clean_currency(self):
        return (self.cleaned_data.get("currency") or self.quote_currency).upper()

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("DELETE"):
            return cleaned

        part = cleaned.get("part")
        quantity = cleaned.get("quantity")
        price_mode = cleaned.get("price_mode") or "auto"

        if part and not cleaned.get("description"):
            cleaned["description"] = part.name
            self.instance.description = part.name
        if part and not cleaned.get("part_number"):
            cleaned["part_number"] = part.IPN
            self.instance.part_number = part.IPN

        if price_mode == "auto" and self._keeps_saved_price():
            # Saving a status or a Sage reference must not reprice a quote that the
            # customer already has.
            cleaned["unit_price"] = self.instance.unit_price = self.saved_unit_price
            cleaned["currency"] = self.instance.currency = self.saved_currency
            return cleaned

        if price_mode == "auto" and part and self.customer and quantity is not None:
            result = resolve_customer_price(self.customer.pk, part.pk, Decimal(quantity))
            if result.found:
                cleaned["unit_price"] = result.unit_price
                cleaned["currency"] = result.currency
                self.instance.unit_price = result.unit_price
                self.instance.currency = result.currency
                self.instance.manual_price = False
                self.instance.price_source = result.source
                self.instance.source_price_break_id = result.price_break_id
                return cleaned

            self.instance.manual_price = True
            self.instance.price_source = "Manual price - customer price not found"
            self.instance.source_price_break_id = None
            cleaned["price_mode"] = "manual"
        else:
            self.instance.manual_price = True
            self.instance.price_source = "Manual price"
            self.instance.source_price_break_id = None

        self.instance.currency = cleaned.get("currency") or self.quote_currency
        return cleaned


class BaseQuoteLineItemFormSet(BaseInlineFormSet):
    """Require at least one meaningful line while allowing every individual field to be blank."""

    def clean(self):
        super().clean()
        if any(self.errors):
            return
        meaningful = False
        for form in self.forms:
            data = getattr(form, "cleaned_data", {})
            if data.get("DELETE"):
                continue
            if data.get("part") or data.get("description") or data.get("part_number"):
                meaningful = True
                break
        if not meaningful:
            raise ValidationError("Add at least one part or custom line-item description.")


QuoteLineItemFormSet = inlineformset_factory(
    Quote,
    QuoteLineItem,
    form=QuoteLineItemForm,
    formset=BaseQuoteLineItemFormSet,
    extra=1,
    can_delete=True,
)
