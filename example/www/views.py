from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_GET, require_POST
from www.forms import SignupForm

COLORS = ["red", "orange", "yellow", "green", "blue", "purple"]


def view(request):
    path = request.path
    template_name = "index"

    if len(path) > 1 and path.startswith("/"):
        template_name = path[1:]

    if template_name == "favicon.ico":
        raise Http404()

    return render(request, f"www/{template_name}.html")


def view_include(request):
    return render(request, "www/view-include.html")


@require_POST
def ajax_form_greeting(request):
    context = {"name": request.POST.get("name"), "greeting": request.POST.get("greeting")}

    return render(request, "www/components/ajax-form-greeting.html", context)


@require_GET
def ajax_form_search(request):
    q = request.GET.get("q", "")
    context = {
        "q": q,
        "searched": True,
        "colors": [color for color in COLORS if q.lower() in color],
    }

    return render(request, "www/components/ajax-form-search.html", context)


@require_POST
def ajax_form_upload(request):
    return render(
        request, "www/components/ajax-form-upload.html", {"file": request.FILES.get("file")}
    )


def attributes(request):
    count = request.GET.get("count", "")
    count = min(int(count), len(COLORS)) if count.isdecimal() else 2
    context = {"count": count, "colors": COLORS[:count], "rows": [[1, 2, 3], [4, 5, 6]]}

    return render(request, "www/attributes.html", context)


def expressions(request):
    context = {"name": request.GET.get("name", ""), "now": timezone.now()}

    return render(request, "www/expressions.html", context)


def forms(request):
    ajax_form = SignupForm(auto_id="ajax_%s")
    regular_form = SignupForm(auto_id="regular_%s")

    if request.is_post and request.is_ajax:
        # Only return the part of the page that `ajax-form` replaces
        name = None
        form = SignupForm(request.POST, auto_id="ajax_%s")

        if form.is_valid():
            name = form.cleaned_data["name"]
            form = ajax_form

        return render(request, "www/components/forms-ajax.html", {"form": form, "name": name})

    if request.is_post:
        regular_form = SignupForm(request.POST, auto_id="regular_%s")

        if regular_form.is_valid():
            messages.success(request, f"Thanks, {regular_form.cleaned_data['name']}!")

            return redirect("www:forms")

    return render(request, "www/forms.html", {"form": ajax_form, "regular_form": regular_form})


def call_and_model(request):
    context = {
        "slugify": slugify,
        "add": lambda a, b: a + b,
        "numbers": [2, 3],
        "make_name": lambda first_name, last_name: f"{first_name} {last_name}",
        "name": {"first_name": "Alice", "last_name": "Smith"},
    }

    return render(request, "www/call-and-model.html", context)
