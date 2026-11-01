import logging
import weakref

import requests
from django import forms
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.utils.translation import gettext_lazy as _
from mosparo_api_client import Client, MosparoException

from mosparo_django.config import FrontendConfig
from mosparo_django.widgets import MosparoWidget

logger = logging.getLogger(__name__)


class MosparoField(forms.BooleanField):
    widget = MosparoWidget

    mosparo_host = None
    mosparo_uuid = None
    mosparo_public_key = None
    mosparo_private_key = None
    mosparo_verify_ssl = True

    callback_ignored_field_types = None
    callback_verifiable_field_types = None
    callback_after_prepare_form_data = None
    ignored_fields = ()

    _form = None
    _verified_form = None
    _verification_error = None

    def __init__(
        self,
        *,
        mosparo_host=None,
        mosparo_uuid=None,
        mosparo_public_key=None,
        mosparo_private_key=None,
        mosparo_verify_ssl=None,
        callback_ignored_field_types=None,
        callback_verifiable_field_types=None,
        callback_after_prepare_form_data=None,
        ignored_fields=None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        if not isinstance(self.widget, MosparoWidget):
            raise ImproperlyConfigured(
                "The widget must be a subclass of mosparo_django.widgets.MosparoWidget"
            )

        if mosparo_host is None:
            mosparo_host = getattr(settings, "MOSPARO_HOST", "")

        if (
            mosparo_uuid is None
            or mosparo_public_key is None
            or mosparo_private_key is None
        ):
            mosparo_uuid = getattr(settings, "MOSPARO_UUID", "")
            mosparo_public_key = getattr(settings, "MOSPARO_PUBLIC_KEY", "")
            mosparo_private_key = getattr(settings, "MOSPARO_PRIVATE_KEY", "")

        if mosparo_verify_ssl is None:
            mosparo_verify_ssl = getattr(settings, "MOSPARO_VERIFY_SSL", True)

        self.mosparo_host = mosparo_host
        self.mosparo_uuid = mosparo_uuid
        self.mosparo_public_key = mosparo_public_key
        self.mosparo_private_key = mosparo_private_key
        self.mosparo_verify_ssl = mosparo_verify_ssl

        self.callback_ignored_field_types = callback_ignored_field_types
        self.callback_verifiable_field_types = callback_verifiable_field_types
        self.callback_after_prepare_form_data = callback_after_prepare_form_data

        if isinstance(ignored_fields, str):
            raise ImproperlyConfigured(
                "ignored_fields must be a list of field names, not a string."
            )
        self.ignored_fields = tuple(ignored_fields or ())

        frontend_config = FrontendConfig(
            self.mosparo_host, self.mosparo_uuid, self.mosparo_public_key
        )
        self.widget.set_frontend_config(frontend_config)

        # Hide the label for the field, important for the invisible mode.
        self.label = ""

    def get_bound_field(self, form, field_name):
        # Remember the form so that clean() can verify the whole submission.
        # Each form instance works on its own deep copy of the fields.
        self._form = weakref.ref(form)
        return super().get_bound_field(form, field_name)

    def validate(self, value):
        return True

    def clean(self, value):
        value = super().clean(value)

        form = self._form() if self._form is not None else None
        if form is None:
            raise ImproperlyConfigured(
                "MosparoField can only be cleaned as part of a form."
            )

        self.verify_data(form)
        return value

    def verify_data(self, form: forms.Form):
        # The submit token can only be verified once. Remember the result so
        # that validating the same form again (e.g. by calling full_clean()
        # repeatedly) doesn't fail because the token has already been used.
        if self._verified_form is not None and self._verified_form() is form:
            if self._verification_error is not None:
                raise self._verification_error
            return

        try:
            self._verify_submission(form)
        except (MosparoException, requests.exceptions.RequestException):
            # mosparo couldn't be reached or returned an invalid response. This
            # isn't a verification result, so it isn't remembered and a later
            # validation of the form asks mosparo again.
            logger.exception("The submission could not be verified with mosparo.")

            raise ValidationError(
                _(
                    "The spam protection is currently unavailable. Please try again later."
                ),
                code="mosparo_unavailable",
            )
        except ValidationError as e:
            self._verification_error = e
            self._verified_form = weakref.ref(form)
            raise

        self._verification_error = None
        self._verified_form = weakref.ref(form)

    def _verify_submission(self, form: forms.Form):
        api_client = Client(
            self.mosparo_host,
            self.mosparo_public_key,
            self.mosparo_private_key,
            self.mosparo_verify_ssl,
        )

        if (
            "_mosparo_submitToken" not in form.data
            or "_mosparo_validationToken" not in form.data
        ):
            raise ValidationError(
                _("mosparo specific fields were not found in the submitted data.")
            )

        data = self.prepare_form_data(form)
        submit_token = form.data["_mosparo_submitToken"]
        validation_token = form.data["_mosparo_validationToken"]

        res = api_client.verify_submission(
            data["form_data"], submit_token, validation_token
        )

        if res is not None:
            verified_fields = res.get_verified_fields()
            required_field_difference = set(data["required_fields"]) - set(
                verified_fields.keys()
            )
            verifiable_field_difference = set(data["verifiable_fields"]) - set(
                verified_fields.keys()
            )

            # The submission is only valid if all required and verifiable fields got verified
            if (
                res.is_submittable()
                and not required_field_difference
                and not verifiable_field_difference
            ):
                return

        raise ValidationError(_("The spam protection could not verify the data."))

    def get_mosparo_host(self):
        return self.mosparo_host

    def get_mosparo_uuid(self):
        return self.mosparo_uuid

    def get_mosparo_public_key(self):
        return self.mosparo_public_key

    def prepare_form_data(self, form: forms.Form):
        data = {"form_data": {}, "required_fields": [], "verifiable_fields": []}

        ignored_field_types = list(IGNORED_FIELD_TYPES)
        if self.callback_ignored_field_types is not None:
            ignored_field_types = self.callback_ignored_field_types(ignored_field_types)
        _check_field_types(ignored_field_types)

        verifiable_field_types = list(VERIFIABLE_FIELD_TYPES)
        if self.callback_verifiable_field_types is not None:
            verifiable_field_types = self.callback_verifiable_field_types(
                verifiable_field_types
            )
        _check_field_types(verifiable_field_types)

        for key, field in form.fields.items():
            if isinstance(field, MosparoField) or key in self.ignored_fields:
                continue

            # The browser doesn't submit disabled fields, but the frontend
            # sends their values anyway. Django renders them with their
            # initial values and ignores submitted values.
            rendered_values = (
                _rendered_values(form[key]) if field.disabled else form.data
            )

            for name, widget in _rendered_widgets(form.add_prefix(key), field.widget):
                # Select the same fields as the mosparo frontend, which only
                # knows about the rendered HTML elements.
                field_type = _html_field_type(widget)
                if field_type in ignored_field_types:
                    continue

                # MultiWidget passes its own attributes to the subwidgets.
                if _has_ignored_class(field.widget) or _has_ignored_class(widget):
                    continue

                if field.required:
                    data["required_fields"].append(name)

                if field_type in verifiable_field_types:
                    data["verifiable_fields"].append(name)

                if getattr(widget, "allow_multiple_selected", False):
                    # The frontend sends a list, even if nothing is selected.
                    if hasattr(rendered_values, "getlist"):
                        data["form_data"][name] = rendered_values.getlist(name)
                    else:
                        data["form_data"][name] = rendered_values.get(name, [])
                elif name in rendered_values:
                    data["form_data"][name] = rendered_values[name]

        if self.callback_after_prepare_form_data is not None:
            data = self.callback_after_prepare_form_data(data)

        return data


# HTML types which are ignored by the mosparo frontend. Submit, reset and
# button inputs aren't even collected, they are ignored here for the same
# effect.
IGNORED_FIELD_TYPES = (
    "password",
    "file",
    "hidden",
    "checkbox",
    "radio",
    "submit",
    "reset",
    "button",
)

VERIFIABLE_FIELD_TYPES = (
    "text",
    "email",
    "url",
    "textarea",
)


def _rendered_widgets(name, widget):
    """
    Yield the HTML name and the widget for every element a widget renders.
    """
    if isinstance(widget, forms.MultiWidget):
        for suffix, subwidget in zip(widget.widgets_names, widget.widgets):
            yield from _rendered_widgets(name + suffix, subwidget)
    else:
        yield name, widget


def _rendered_values(bound_field):
    """
    Return the values of the HTML elements rendered for a bound field, the
    same values the frontend reads from the elements.
    """
    widget = bound_field.field.widget
    context = widget.get_context(bound_field.html_name, bound_field.value(), {})
    return dict(_walk_rendered_values(widget, context["widget"]))


def _walk_rendered_values(widget, context):
    if isinstance(widget, forms.MultiWidget):
        for subwidget, subcontext in zip(widget.widgets, context["subwidgets"]):
            yield from _walk_rendered_values(subwidget, subcontext)
    else:
        yield context["name"], _rendered_value(widget, context)


def _rendered_value(widget, context):
    if isinstance(widget, forms.Select):
        options = [
            option
            for _group, group_options, _index in context["optgroups"]
            for option in group_options
        ]
        selected = [str(o["value"]) for o in options if o["selected"]]
        if widget.allow_multiple_selected:
            return selected
        # Browsers select the first option if no option is selected
        if not selected and options:
            selected = [str(options[0]["value"])]
        return selected[0] if selected else ""
    # format_value() returns None if no value attribute is rendered
    value = context["value"]
    return "" if value is None else str(value)


def _html_field_type(widget):
    """
    Return the HTML type of the element rendered by the widget: the type
    attribute for inputs, "textarea" or "select" otherwise.
    """
    if isinstance(widget, forms.Textarea):
        return "textarea"
    if isinstance(widget, forms.Select):
        return "select"
    return getattr(widget, "input_type", None)


def _has_ignored_class(widget):
    return "mosparo__ignored-field" in str(widget.attrs.get("class", "")).split()


def _check_field_types(field_types):
    for field_type in field_types:
        if not isinstance(field_type, str) or field_type != field_type.lower():
            raise ImproperlyConfigured(
                f"Field types are HTML types such as 'password' or 'textarea',"
                f" got {field_type!r}. mosparo-django 2.0 doesn't support field"
                f" or widget classes anymore."
            )
