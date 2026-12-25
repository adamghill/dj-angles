from django.http import Http404
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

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
