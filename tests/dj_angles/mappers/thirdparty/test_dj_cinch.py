import pytest
from django.template import Engine

from dj_angles.replacers import convert_template


@pytest.mark.parametrize(
    "attributes, kind, mode, name",
    [
        ("css", "css", "file", None),
        ("js", "js", "file", None),
        ("type='js'", "js", "file", None),
        ("css inline", "css", "inline", None),
        ("css preload", "css", "preload", None),
        ("css file name='site'", "css", "file", "site"),
    ],
)
def test_compiles(attributes, kind, mode, name):
    engine = Engine(libraries={"compress": "dj_cinch.templatetags.compress"})
    html = f"{{% load compress %}}<dj-compress {attributes}></dj-compress>"

    node = engine.from_string(convert_template(html)).nodelist[-1]

    assert (node.kind, node.mode, node.name) == (kind, mode, name)
