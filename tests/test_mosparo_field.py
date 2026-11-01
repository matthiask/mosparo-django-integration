import datetime

import pytest
import requests
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.forms import (
    BooleanField,
    CharField,
    CheckboxSelectMultiple,
    ChoiceField,
    DateField,
    FileField,
    Form,
    HiddenInput,
    IntegerField,
    MultipleChoiceField,
    NullBooleanField,
    PasswordInput,
    RadioSelect,
    SplitDateTimeField,
    SplitDateTimeWidget,
    SplitHiddenDateTimeWidget,
    Textarea,
    TextInput,
    URLField,
    Widget,
)
from django.forms.widgets import Input
from django.http import QueryDict
from mosparo_api_client import RequestHelper, VerificationResult

from mosparo_django.fields import MosparoField


def test_mosparo_field():
    mf = MosparoField()

    assert "https://host.local" == mf.get_mosparo_host()
    assert "uuid" == mf.get_mosparo_uuid()
    assert "public_key" == mf.get_mosparo_public_key()
    assert mf.validate(1) is True


def test_mosparo_field_custom_args():
    mf = MosparoField(
        mosparo_host="https://custom-test.local",
        mosparo_uuid="custom_uuid",
        mosparo_public_key="custom_public_key",
        mosparo_private_key="custom_private_key",
    )

    assert "https://custom-test.local" == mf.get_mosparo_host()
    assert "custom_uuid" == mf.get_mosparo_uuid()
    assert "custom_public_key" == mf.get_mosparo_public_key()
    assert mf.validate(1) is True

    assert "https://custom-test.local" == mf.widget.frontend_config.get_host()
    assert "custom_uuid" == mf.widget.frontend_config.get_uuid()
    assert "custom_public_key" == mf.widget.frontend_config.get_public_key()


def test_mosparo_field_custom_widget():
    class CustomMosparoField(MosparoField):
        widget = Widget

    with pytest.raises(ImproperlyConfigured) as exc:
        CustomMosparoField()

    assert (
        "The widget must be a subclass of mosparo_django.widgets.MosparoWidget"
        in str(exc.value)
    )


def test_mosparo_field_verify_data_without_mosparo_tokens():
    class DummyForm(Form):
        data = {"name": "Test"}

    form = DummyForm()
    mf = MosparoField()

    with pytest.raises(ValidationError) as exc:
        mf.verify_data(form)

    assert "mosparo specific fields were not found in the submitted data." in str(
        exc.value
    )


def test_mosparo_field_verify_data(requests_mock):
    # Prepare the form
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        password = CharField(label="Password", max_length=255, widget=PasswordInput)

    data = QueryDict(
        "name=Test&_mosparo_submitToken=submitToken&_mosparo_validationToken=validationToken"
    )
    form = DummyForm(data=data)

    form.is_valid()

    # Prepare the API request
    public_key = "public_key"
    private_key = "private_key"
    validation_token = "validationToken"
    form_data = {"name": "Test"}

    request_helper = RequestHelper(public_key, private_key)

    prepared_form_data = request_helper.prepare_form_data(form_data)
    form_signature = request_helper.create_form_data_hmac_hash(prepared_form_data)

    validation_signature = request_helper.create_hmac_hash(validation_token)
    verification_signature = request_helper.create_hmac_hash(
        validation_signature + form_signature
    )

    requests_mock.post(
        "https://host.local/api/v1/verification/verify",
        json={
            "valid": True,
            "verificationSignature": verification_signature,
            "verifiedFields": {"name": VerificationResult.FIELD_VALID},
            "issues": [],
        },
        status_code=200,
    )

    mf = MosparoField()
    mf.verify_data(form)


def test_mosparo_field_verify_data_with_ignored_field(requests_mock):
    # Prepare the form
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        email = CharField(
            label="Email",
            max_length=255,
            widget=TextInput(attrs={"class": "mosparo__ignored-field"}),
        )
        password = CharField(label="Password", max_length=255, widget=PasswordInput)

    data = QueryDict(
        "name=Test&email=test@example.com&_mosparo_submitToken=submitToken&_mosparo_validationToken=validationToken"
    )
    form = DummyForm(data=data)

    form.is_valid()

    # Prepare the API request
    public_key = "public_key"
    private_key = "private_key"
    validation_token = "validationToken"
    form_data = {"name": "Test"}

    request_helper = RequestHelper(public_key, private_key)

    prepared_form_data = request_helper.prepare_form_data(form_data)
    form_signature = request_helper.create_form_data_hmac_hash(prepared_form_data)

    validation_signature = request_helper.create_hmac_hash(validation_token)
    verification_signature = request_helper.create_hmac_hash(
        validation_signature + form_signature
    )

    requests_mock.post(
        "https://host.local/api/v1/verification/verify",
        json={
            "valid": True,
            "verificationSignature": verification_signature,
            "verifiedFields": {"name": VerificationResult.FIELD_VALID},
            "issues": [],
        },
        status_code=200,
    )

    mf = MosparoField()
    mf.verify_data(form)


def test_mosparo_field_verify_data_with_ignored_callback(requests_mock):
    # Prepare the form
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        password = CharField(label="Password", max_length=255, widget=PasswordInput)

    data = QueryDict(
        "name=Test&_mosparo_submitToken=submitToken&_mosparo_validationToken=validationToken"
    )
    form = DummyForm(data=data)

    form.is_valid()

    # Prepare the API request
    public_key = "public_key"
    private_key = "private_key"
    validation_token = "validationToken"
    form_data = {"name": "Test"}

    request_helper = RequestHelper(public_key, private_key)

    prepared_form_data = request_helper.prepare_form_data(form_data)
    form_signature = request_helper.create_form_data_hmac_hash(prepared_form_data)

    validation_signature = request_helper.create_hmac_hash(validation_token)
    verification_signature = request_helper.create_hmac_hash(
        validation_signature + form_signature
    )

    requests_mock.post(
        "https://host.local/api/v1/verification/verify",
        json={
            "valid": True,
            "verificationSignature": verification_signature,
            "verifiedFields": {"name": VerificationResult.FIELD_VALID},
            "issues": [],
        },
        status_code=200,
    )

    def test_callback(types):
        return []

    mf = MosparoField(callback_ignored_field_types=test_callback)

    with pytest.raises(ValidationError) as exc:
        # Fails because the password field was not ignored and was missing in the list of verified fields
        mf.verify_data(form)

    assert "The spam protection could not verify the data." in str(exc.value)


def test_mosparo_field_verify_data_with_verifiable_callback(requests_mock):
    class TestInput(Input):
        input_type = "search"

    # Prepare the form
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        url = URLField(label="URL", max_length=255, required=False)
        test_field = CharField(
            label="Test", max_length=255, required=False, widget=TestInput
        )

    data = QueryDict(
        "name=Test&_mosparo_submitToken=submitToken&_mosparo_validationToken=validationToken"
    )
    form = DummyForm(data=data)

    form.is_valid()

    # Prepare the API request
    public_key = "public_key"
    private_key = "private_key"
    validation_token = "validationToken"
    form_data = {"name": "Test"}

    request_helper = RequestHelper(public_key, private_key)

    prepared_form_data = request_helper.prepare_form_data(form_data)
    form_signature = request_helper.create_form_data_hmac_hash(prepared_form_data)

    validation_signature = request_helper.create_hmac_hash(validation_token)
    verification_signature = request_helper.create_hmac_hash(
        validation_signature + form_signature
    )

    requests_mock.post(
        "https://host.local/api/v1/verification/verify",
        json={
            "valid": True,
            "verificationSignature": verification_signature,
            "verifiedFields": {
                "name": VerificationResult.FIELD_VALID,
                "url": VerificationResult.FIELD_VALID,
            },
            "issues": [],
        },
        status_code=200,
    )

    def test_callback(types):
        # Search inputs are not verifiable by default
        return [*types, "search"]

    mf = MosparoField(callback_verifiable_field_types=test_callback)

    with pytest.raises(ValidationError) as exc:
        mf.verify_data(form)

    # Fails, because not all verifiable fields got verified (the search field was missing)
    assert "The spam protection could not verify the data." in str(exc.value)


def test_mosparo_field_selects_fields_by_html_type():
    class CustomPasswordInput(PasswordInput):
        pass

    class SecretInput(Input):
        input_type = "hidden"

    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        message = CharField(widget=Textarea)
        password = CharField(widget=CustomPasswordInput)
        secret = CharField(widget=SecretInput)
        token = CharField(widget=HiddenInput)
        accept = BooleanField()
        choice = ChoiceField(choices=[("a", "A")], widget=RadioSelect)
        choices = MultipleChoiceField(
            choices=[("a", "A")], widget=CheckboxSelectMultiple
        )
        attachment = FileField()
        number = IntegerField()
        maybe = NullBooleanField(required=False)
        mosparo = MosparoField()

    form = DummyForm(
        data=QueryDict(
            "name=Test&message=Hello&password=secret&secret=x&token=y&accept=on"
            "&choice=a&choices=a&number=42&maybe=true"
        )
    )

    # The same fields the mosparo frontend collects: the select rendered by
    # the NullBooleanField is included, number inputs are included but
    # aren't verifiable.
    assert form.fields["mosparo"].prepare_form_data(form) == {
        "form_data": {
            "name": "Test",
            "message": "Hello",
            "number": "42",
            "maybe": "true",
        },
        "required_fields": ["name", "message", "number"],
        "verifiable_fields": ["name", "message"],
    }


def test_mosparo_field_select_multiple():
    class DummyForm(Form):
        tags = MultipleChoiceField(choices=[("a", "A"), ("b", "B")])
        other = MultipleChoiceField(choices=[("a", "A")], required=False)

    form = DummyForm(data=QueryDict("tags=a&tags=b"))
    mf = MosparoField()

    # The frontend sends lists, also when nothing has been selected
    assert mf.prepare_form_data(form) == {
        "form_data": {"tags": ["a", "b"], "other": []},
        "required_fields": ["tags"],
        "verifiable_fields": [],
    }

    form = DummyForm(data={"tags": ["a"]})
    assert mf.prepare_form_data(form)["form_data"] == {"tags": ["a"], "other": []}


def test_mosparo_field_multi_widget():
    class DummyForm(Form):
        when = SplitDateTimeField()
        hidden_when = SplitDateTimeField(widget=SplitHiddenDateTimeWidget)
        ignored_when = SplitDateTimeField(
            widget=SplitDateTimeWidget(attrs={"class": "mosparo__ignored-field"})
        )

    form = DummyForm(
        data=QueryDict(
            "when_0=2026-11-01&when_1=12:00&hidden_when_0=2026-11-01"
            "&hidden_when_1=12:00&ignored_when_0=2026-11-01&ignored_when_1=12:00"
        )
    )

    # The browser submits one value per subwidget
    assert MosparoField().prepare_form_data(form) == {
        "form_data": {"when_0": "2026-11-01", "when_1": "12:00"},
        "required_fields": ["when_0", "when_1"],
        "verifiable_fields": ["when_0", "when_1"],
    }


def test_mosparo_field_field_types_must_be_html_types():
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)

    form = DummyForm(data=QueryDict("name=Test"))

    for callbacks in [
        {"callback_ignored_field_types": lambda types: [*types, PasswordInput]},
        {"callback_ignored_field_types": lambda types: [*types, "PasswordInput"]},
        {"callback_verifiable_field_types": lambda types: [*types, TextInput]},
    ]:
        with pytest.raises(ImproperlyConfigured, match="HTML types"):
            MosparoField(**callbacks).prepare_form_data(form)


def test_mosparo_field_verify_data_with_after_data_callback(requests_mock):
    class TestInput(TextInput):
        pass

    # Prepare the form
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        url = URLField(label="URL", max_length=255, required=False)
        test_field = CharField(
            label="Test", max_length=255, required=False, widget=TestInput
        )

    data = QueryDict(
        "name=Test&_mosparo_submitToken=submitToken&_mosparo_validationToken=validationToken"
    )
    form = DummyForm(data=data)

    form.is_valid()

    # Prepare the API request
    public_key = "public_key"
    private_key = "private_key"
    validation_token = "validationToken"
    form_data = {"name": "Test"}

    request_helper = RequestHelper(public_key, private_key)

    prepared_form_data = request_helper.prepare_form_data(form_data)
    form_signature = request_helper.create_form_data_hmac_hash(prepared_form_data)

    validation_signature = request_helper.create_hmac_hash(validation_token)
    verification_signature = request_helper.create_hmac_hash(
        validation_signature + form_signature
    )

    requests_mock.post(
        "https://host.local/api/v1/verification/verify",
        json={
            "valid": True,
            "verificationSignature": verification_signature,
            "verifiedFields": {
                "name": VerificationResult.FIELD_VALID,
                "url": VerificationResult.FIELD_VALID,
            },
            "issues": [],
        },
        status_code=200,
    )

    def test_callback(data):
        data["required_fields"].append("test-field")
        return data

    mf = MosparoField(callback_after_prepare_form_data=test_callback)

    with pytest.raises(ValidationError) as exc:
        mf.verify_data(form)

    assert "The spam protection could not verify the data." in str(exc.value)


def test_mosparo_field_verify_data_validation_error(requests_mock):
    # Prepare the form
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)

    data = QueryDict(
        "name=Test&_mosparo_submitToken=submitToken&_mosparo_validationToken=validationToken"
    )
    form = DummyForm(data=data)

    form.is_valid()

    # Prepare the API request
    public_key = "public_key"
    private_key = "private_key"
    validation_token = "validationToken"
    form_data = {"name": "Test"}

    request_helper = RequestHelper(public_key, private_key)

    prepared_form_data = request_helper.prepare_form_data(form_data)
    form_signature = request_helper.create_form_data_hmac_hash(prepared_form_data)

    validation_signature = request_helper.create_hmac_hash(validation_token)
    verification_signature = request_helper.create_hmac_hash(
        validation_signature + form_signature
    )

    requests_mock.post(
        "https://host.local/api/v1/verification/verify",
        json={
            "valid": False,
            "verificationSignature": verification_signature,
            "verifiedFields": {"name": VerificationResult.FIELD_VALID},
            "issues": [],
        },
        status_code=200,
    )

    mf = MosparoField()

    with pytest.raises(ValidationError) as exc:
        mf.verify_data(form)

    assert "The spam protection could not verify the data." in str(exc.value)


def test_mosparo_field_clean_outside_of_form():
    mf = MosparoField()

    with pytest.raises(ImproperlyConfigured):
        mf.clean(None)


def test_mosparo_field_in_plain_form(requests_mock):
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        mosparo = MosparoField()

    request_helper = RequestHelper("public_key", "private_key")
    prepared_form_data = request_helper.prepare_form_data({"name": "Test"})
    form_signature = request_helper.create_form_data_hmac_hash(prepared_form_data)
    validation_signature = request_helper.create_hmac_hash("validationToken")
    verification_signature = request_helper.create_hmac_hash(
        validation_signature + form_signature
    )

    requests_mock.post(
        "https://host.local/api/v1/verification/verify",
        json={
            "valid": True,
            "verificationSignature": verification_signature,
            "verifiedFields": {"name": VerificationResult.FIELD_VALID},
            "issues": [],
        },
        status_code=200,
    )

    form = DummyForm(
        data=QueryDict(
            "name=Test&_mosparo_submitToken=submitToken&_mosparo_validationToken=validationToken"
        )
    )

    assert form.is_valid() is True
    assert requests_mock.call_count == 1

    # Validating again doesn't hit the API, the submit token has been used
    form.full_clean()
    assert form.is_valid() is True
    assert requests_mock.call_count == 1


def test_mosparo_field_in_prefixed_form(requests_mock):
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        mosparo = MosparoField()

    request_helper = RequestHelper("public_key", "private_key")
    prepared_form_data = request_helper.prepare_form_data({"contact-name": "Test"})
    form_signature = request_helper.create_form_data_hmac_hash(prepared_form_data)
    validation_signature = request_helper.create_hmac_hash("validationToken")
    verification_signature = request_helper.create_hmac_hash(
        validation_signature + form_signature
    )

    requests_mock.post(
        "https://host.local/api/v1/verification/verify",
        json={
            "valid": True,
            "verificationSignature": verification_signature,
            "verifiedFields": {"contact-name": VerificationResult.FIELD_VALID},
            "issues": [],
        },
        status_code=200,
    )

    # The mosparo tokens are added by the frontend and are never prefixed
    form = DummyForm(
        data=QueryDict(
            "contact-name=Test&_mosparo_submitToken=submitToken&_mosparo_validationToken=validationToken"
        ),
        prefix="contact",
    )

    assert form.fields["mosparo"].prepare_form_data(form) == {
        "form_data": {"contact-name": "Test"},
        "required_fields": ["contact-name"],
        "verifiable_fields": ["contact-name"],
    }
    assert form.is_valid() is True


def test_mosparo_field_repeated_full_clean_keeps_error():
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        mosparo = MosparoField()

    form = DummyForm({"name": "Test"})

    assert form.is_valid() is False
    form.full_clean()
    assert form.is_valid() is False
    assert "mosparo" in form.errors


def test_mosparo_field_retries_after_connection_error(requests_mock, caplog):
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        mosparo = MosparoField()

    request_helper = RequestHelper("public_key", "private_key")
    prepared_form_data = request_helper.prepare_form_data({"name": "Test"})
    form_signature = request_helper.create_form_data_hmac_hash(prepared_form_data)
    validation_signature = request_helper.create_hmac_hash("validationToken")
    verification_signature = request_helper.create_hmac_hash(
        validation_signature + form_signature
    )

    form = DummyForm(
        data=QueryDict(
            "name=Test&_mosparo_submitToken=submitToken&_mosparo_validationToken=validationToken"
        )
    )

    # mosparo is not reachable, the error must not be cached as a result
    requests_mock.post(
        "https://host.local/api/v1/verification/verify",
        exc=requests.exceptions.ConnectTimeout,
    )
    form.full_clean()

    assert form.is_valid() is False
    assert form.errors == {
        "mosparo": [
            "The spam protection is currently unavailable. Please try again later."
        ]
    }
    assert "The submission could not be verified with mosparo." in caplog.text

    # mosparo is reachable again, the submission gets verified
    requests_mock.post(
        "https://host.local/api/v1/verification/verify",
        json={
            "valid": True,
            "verificationSignature": verification_signature,
            "verifiedFields": {"name": VerificationResult.FIELD_VALID},
            "issues": [],
        },
        status_code=200,
    )
    form.full_clean()

    assert form.is_valid() is True
    assert requests_mock.call_count == 2


def test_mosparo_field_invalid_response(requests_mock):
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        mosparo = MosparoField()

    # For example, a proxy in front of mosparo returns an HTML error page
    requests_mock.post(
        "https://host.local/api/v1/verification/verify",
        text="<html>502 Bad Gateway</html>",
        status_code=502,
    )

    form = DummyForm(
        data=QueryDict(
            "name=Test&_mosparo_submitToken=submitToken&_mosparo_validationToken=validationToken"
        )
    )

    assert form.is_valid() is False
    assert form.errors == {
        "mosparo": [
            "The spam protection is currently unavailable. Please try again later."
        ]
    }


def test_mosparo_field_ignored_fields():
    class DummyForm(Form):
        name = CharField(label="Name", max_length=255)
        comment = CharField(widget=Textarea)
        when = SplitDateTimeField()
        mosparo = MosparoField(ignored_fields=["comment", "when"])

    # The mosparo__ignored-field class has only been added in the frontend
    form = DummyForm(
        data=QueryDict(
            "contact-name=Test&contact-comment=Hello"
            "&contact-when_0=2026-11-01&contact-when_1=12:00"
        ),
        prefix="contact",
    )

    assert form.fields["mosparo"].prepare_form_data(form) == {
        "form_data": {"contact-name": "Test"},
        "required_fields": ["contact-name"],
        "verifiable_fields": ["contact-name"],
    }


def test_mosparo_field_ignored_fields_string():
    with pytest.raises(ImproperlyConfigured, match="list of field names"):
        MosparoField(ignored_fields="comment")


def test_mosparo_field_keyword_only_arguments():
    with pytest.raises(TypeError):
        MosparoField("Spam protection")


def test_mosparo_field_disabled_fields():
    class DummyForm(Form):
        name = CharField(disabled=True, initial="Initial")
        empty = CharField(disabled=True, required=False)
        message = CharField(widget=Textarea, disabled=True, initial="Hello")
        when = SplitDateTimeField(
            disabled=True, initial=datetime.datetime(2026, 11, 1, 12, 0)
        )
        date = DateField(disabled=True, initial=datetime.date(2026, 11, 1))
        choice = ChoiceField(
            choices=[("a", "A"), ("b", "B")], disabled=True, initial="b"
        )
        first_choice = ChoiceField(choices=[("a", "A"), ("b", "B")], disabled=True)
        tags = MultipleChoiceField(
            choices=[("a", "A"), ("b", "B")], disabled=True, initial=["a", "b"]
        )
        maybe = NullBooleanField(disabled=True, initial=False)
        secret = CharField(widget=HiddenInput, disabled=True, initial="x")

    # The browser doesn't submit disabled fields, Django ignores submitted
    # values for them. The frontend sends the rendered values.
    form = DummyForm(data=QueryDict("name=Changed&tags=a"), prefix="f")

    assert MosparoField().prepare_form_data(form) == {
        "form_data": {
            "f-name": "Initial",
            "f-empty": "",
            "f-message": "Hello",
            "f-when_0": "2026-11-01",
            "f-when_1": "12:00:00",
            "f-date": "2026-11-01",
            "f-choice": "b",
            "f-first_choice": "a",
            "f-tags": ["a", "b"],
            "f-maybe": "false",
        },
        "required_fields": [
            "f-name",
            "f-message",
            "f-when_0",
            "f-when_1",
            "f-date",
            "f-choice",
            "f-first_choice",
            "f-tags",
            "f-maybe",
        ],
        "verifiable_fields": [
            "f-name",
            "f-empty",
            "f-message",
            "f-when_0",
            "f-when_1",
            "f-date",
        ],
    }
