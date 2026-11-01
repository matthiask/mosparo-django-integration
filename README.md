&nbsp;
<p align="center">
    <img src="https://github.com/mosparo/mosparo/blob/master/assets/images/mosparo-logo.svg?raw=true" alt="mosparo logo contains a bird with the name Mo and the mosparo text"/>
</p>

<h1 align="center">
    Integration for Django
</h1>
<p align="center">
    This Django app offers the needed field and widget class to add mosparo to your Django form.
</p>

-----

## Description

With this Django app, you can protect your forms with mosparo. Install the app, configure it and add the field to your forms.

## How to use

Please see our [How to use](https://mosparo.io/how-to-use/) introduction on our website to learn how to use mosparo in your form.

In step 3 of the how-to-use explanation, you must integrate mosparo into your website. Please follow the [Installation](#installation) part below for this process.

In step 4 of the how-to-use explanation, you must connect your website with your mosparo project. Please follow the [Usage](#usage) part below.

## Installation

### Install using pip

Install this app by using pip:

```commandline
pip install mosparo_django
```

### Build from source

You need the module `build` to build the module from source.

1. Clone the repository
2. Build the package
```commandline
python -m build
```
3. Install the package
```commandline
pip install dist/mosparo_django-1.0.2-py3-none-any.whl
```

## Usage

1. Create a project in your mosparo installation
2. Edit the `settings.py` file of your project
2. Add the mosparo integration to the list of enabled apps:
```python
INSTALLED_APPS = [
    # ...
    "mosparo_django",
]
```
3. Specify the configuration for mosparo:
```python
MOSPARO_HOST = "https://..."
MOSPARO_UUID = "..."
MOSPARO_PUBLIC_KEY = "..."
MOSPARO_PRIVATE_KEY = "..."
MOSPARO_VERIFY_SSL = True
```
4. Add the mosparo field to your form:
```python
from django import forms
from mosparo_django.fields import MosparoField


class Form(forms.Form):
    # Your other fields...
    mosparo = MosparoField(label="Spam protection")
```
5. Test your form and verify that everything works correctly and you see the submission in mosparo.

### Verification

The field verifies the submitted data with mosparo when the form is validated (for example, when calling `form.is_valid()`). If the verification fails, the error is attached to the mosparo field. No changes to the form class are needed, any `django.forms.Form` works.

### Specify the connection details on the field

You can also specify the connection details on the field. For that, please add the field to your form and specify the connection settings by setting the parameters `mosparo_host`, `mosparo_uuid`, `mosparo_public_key`, `mosparo_private_key`, and `mosparo_verify_ssl`. If you want to change the UUID, public or private key, you have to specify all these three values because these depend on the project and if you want to connect the field to a different project, all three values will be different.

```python
from django import forms
from mosparo_django.fields import MosparoField


class Form(forms.Form):
    # Your other fields...
    mosparo = MosparoField(
        label="Spam protection",
        mosparo_uuid="123",
        mosparo_public_key="test_key",
        mosparo_private_key="private_key",
    )
```

### Filter the field types and form data

The MosparoField offers some callback methods to adjust the behavior of the field.

```python
from django import forms
from mosparo_django.fields import MosparoField


class Form(forms.Form):
    # Your other fields...
    mosparo = MosparoField(
        callback_ignored_field_types=None,
        callback_verifiable_field_types=None,
        callback_after_prepare_form_data=None,
        ignored_fields=None,
    )
```

| Argument name                      | Description                                                                                                                                          |
|------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------|
| `callback_ignored_field_types`     | Gets and returns a list of HTML types which should be ignored (Example: `"password"`)                                                                |
| `callback_verifiable_field_types`  | Gets and returns a list of HTML types which are verifiable (Example: `"text"`)                                                                       |
| `callback_after_prepare_form_data` | Gets the dict with all prepared form data, the required field names, and the verifiable field names as argument and expects the same to be returned. |
| `ignored_fields`                   | A list of form field names which should be ignored (Example: `["comment"]`). Prefixes are added automatically.                                     |

The fields are selected by the HTML elements their widgets render, the same way the mosparo frontend selects them. The HTML type is the `type` attribute of `<input>` elements (the widget's `input_type`), `"textarea"` for `<textarea>` and `"select"` for `<select>` elements. Widgets rendering several elements such as `SplitDateTimeWidget` contribute one field per element, using the names the browser submits (e.g. `when_0` and `when_1`).

Disabled fields aren't submitted by the browser, but the mosparo frontend still sends their values to mosparo. The integration therefore verifies the values Django rendered for them, i.e. their initial values.

By default, the types `password`, `file`, `hidden`, `checkbox`, `radio`, `submit`, `reset` and `button` are ignored, and the types `text`, `email`, `url` and `textarea` are verifiable. Fields can also be ignored by adding the `mosparo__ignored-field` CSS class to their widget, which the mosparo frontend respects too. The class has to be added to the widget's `attrs` in Python, e.g. `forms.TextInput(attrs={"class": "mosparo__ignored-field"})`. A class which is only added in a template or with JavaScript is invisible to the integration: the frontend ignores the field while the integration still expects it to be verified, and the verification fails. In this case, list the field in `ignored_fields`:

```python
mosparo = MosparoField(ignored_fields=["comment"])
```

Fields listed in `ignored_fields` must also be ignored by the frontend, otherwise mosparo reports them as missing and the verification fails.

To also verify search fields:

```python
mosparo = MosparoField(
    callback_verifiable_field_types=lambda types: [*types, "search"],
)
```

## Upgrading to 2.0

- `mosparo_django.forms.MosparoForm` has been removed. `MosparoField` verifies the submission when the form is validated, so use `django.forms.Form` (or any other form class) instead, and remove calls to `self.fields["mosparo"].verify_data(self)` from `Form.clean()`.
- `MosparoField` only accepts keyword arguments. Positional arguments used to be assigned to the mosparo connection details in order, e.g. `MosparoField("Spam protection")` set the mosparo host, and now raise a `TypeError`.
- The undocumented `form.valid` attribute isn't set anymore. Use `form.is_valid()`, a failed verification is reported as an error of the mosparo field.
- The fields are selected by the HTML elements their widgets render, the same way as in the mosparo frontend. This fixes the verification of forms with `NullBooleanField`, multiple selects and widgets rendering several elements such as `SplitDateTimeWidget`, but it can change which fields are verified for custom widgets.
- `callback_ignored_field_types` and `callback_verifiable_field_types` receive and return lists of HTML types such as `"password"` or `"textarea"` instead of field and widget classes. Classes and class names raise `ImproperlyConfigured`. See [Filter the field types and form data](#filter-the-field-types-and-form-data).

## License

mosparo Integration for Django is open-sourced software licensed under the [MIT License](https://opensource.org/licenses/MIT).
Please see the [LICENSE](LICENSE) file for the full license.

## Contributing

### Translate mosparo Integration for Django

We're using [Weblate](https://weblate.org/) to translate the mosparo Integration for Django. If you want to help translate the mosparo Integration for Django, please head over to our Weblate project: https://hosted.weblate.org/projects/mosparo/integration_django/

#### List of translators

| Language  | Language Code | Contributors                                                             |
|-----------|---------------|--------------------------------------------------------------------------|
| German    | de            | mosparo Core Developers                                                  |
| Estonian  | et            | [jrthwlate](https://hosted.weblate.org/user/jrthwlate/)                  |
| French    | fr            | [Bamowen](https://hosted.weblate.org/user/Bamowen/)                      |
| Croatian  | hr            | [milotype](https://hosted.weblate.org/user/milotype/)                    |
| Korean    | ko            | [MarongHappy](https://hosted.weblate.org/user/MarongHappy/)              |
| Tamil     | ta            | [TamilNeram](https://hosted.weblate.org/user/TamilNeram/)                |
| Turkish   | tr            | [ersen](https://hosted.weblate.org/user/ersen/), mosparo Core Developers |
| Ukrainian | uk            | [kefir2105](https://hosted.weblate.org/user/kefir2105/)                  |

Thank you for helping to make the mosparo Integration for Django better.
