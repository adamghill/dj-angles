import time

from dj_angles.replacers.variables import replace_variables


def test_unclosed_variable_is_fast():
    # Short enough to fail instead of hang if the time doubles for each character
    html = "{{ " + "a" * 26
    start = time.perf_counter()

    assert replace_variables(html) == html
    assert time.perf_counter() - start < 1


def test_unclosed_variable_before_text():
    html = "<p>{{ user.first_name </p><p>hello there</p>{{ a or b }}"

    assert replace_variables(html).startswith(
        "<p>{{ user.first_name </p><p>hello there</p>{% if a %}"
    )
