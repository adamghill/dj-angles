import pytest
from django.contrib.auth.models import User
from django.template import Context, Template
from django.template.base import Token, TokenType, VariableDoesNotExist
from django.template.context import RenderContext
from django.utils.safestring import mark_safe
from example.book.models import Book

from dj_angles.templatetags.call import do_call


def test_no_args():
    token = Token(TokenType.BLOCK, contents="call set_name as name")
    node = do_call(None, token)

    context = RenderContext({"set_name": lambda: "Alice"})
    node.render(context)

    assert context["name"] == "Alice"


def test_str_arg():
    token = Token(TokenType.BLOCK, contents="call set_name('Bob') as name")
    node = do_call(None, token)

    context = RenderContext({"set_name": lambda s: s.upper()})
    node.render(context)

    assert context["name"] == "BOB"


def test_multiple_args():
    token = Token(TokenType.BLOCK, contents="call set_name('Hello', 4) as name")
    node = do_call(None, token)

    context = RenderContext({"set_name": lambda s, n: s * n})
    node.render(context)

    assert context["name"] == "HelloHelloHelloHello"


def test_dictionary():
    token = Token(TokenType.BLOCK, contents="call set_name(dictionary) as name")
    node = do_call(None, token)

    context = RenderContext({"dictionary": {"name": "Hello"}, "set_name": lambda obj: obj["name"]})
    node.render(context)

    assert context["name"] == "Hello"


def test_dictionary_key_template_variable():
    token = Token(TokenType.BLOCK, contents="call set_name({name_key: 'phil'}) as name")
    node = do_call(None, token)

    context = RenderContext({"name_key": "name", "set_name": lambda obj: obj["name"]})
    node.render(context)

    assert context["name"] == "phil"


def test_dictionary_value_template_variable():
    token = Token(TokenType.BLOCK, contents="call set_name({'name': name1}) as name")
    node = do_call(None, token)

    context = RenderContext({"name1": "greg", "set_name": lambda obj: obj["name"]})
    node.render(context)

    assert context["name"] == "greg"


def test_list():
    token = Token(TokenType.BLOCK, contents="call set_names(names) as names")
    node = do_call(None, token)

    context = RenderContext({"names": ["joe", "george"], "set_names": lambda obj: obj[0] + obj[1]})
    node.render(context)

    assert context["names"] == "joegeorge"


def test_list_template_variable():
    token = Token(TokenType.BLOCK, contents="call set_names([name1, name2]) as names")
    node = do_call(None, token)

    context = RenderContext(
        {"name1": "ross", "name2": "rachel", "set_names": lambda obj: obj[0] + obj[1]}
    )
    node.render(context)

    assert context["names"] == "rossrachel"


def test_true():
    token = Token(TokenType.BLOCK, contents="call set_name(True) as name")
    node = do_call(None, token)

    context = RenderContext({"set_name": lambda t: "Hello" if t else "Goodbye"})
    node.render(context)

    assert context["name"] == "Hello"


def test_false():
    token = Token(TokenType.BLOCK, contents="call set_name(False) as name")
    node = do_call(None, token)

    context = RenderContext({"set_name": lambda t: "Hello" if t else "Goodbye"})
    node.render(context)

    assert context["name"] == "Goodbye"


def test_none():
    token = Token(TokenType.BLOCK, contents="call set_name(None) as name")
    node = do_call(None, token)

    context = RenderContext({"set_name": lambda t: "Hello" if t is not None else "Goodbye"})
    node.render(context)

    assert context["name"] == "Goodbye"


def test_date():
    # Testing that the casters got removed
    token = Token(TokenType.BLOCK, contents="call add_day('2025-03-11') as d")
    node = do_call(None, token)

    context = RenderContext({"add_day": lambda d: d})
    node.render(context)

    assert context["d"] == "2025-03-11"


def test_datetime():
    # Testing that the casters got removed
    token = Token(TokenType.BLOCK, contents="call add_day('2025-03-11T01:02:03') as dt")
    node = do_call(None, token)

    context = RenderContext({"add_day": lambda dt: dt})
    node.render(context)

    assert context["dt"] == "2025-03-11T01:02:03"


def test_time():
    # Testing that the casters got removed
    token = Token(TokenType.BLOCK, contents="call set_time('01:02:03') as t")
    node = do_call(None, token)

    context = RenderContext({"set_time": lambda t: t})
    node.render(context)

    assert context["t"] == "01:02:03"


def test_uuid():
    # Testing that the casters got removed
    token = Token(
        TokenType.BLOCK, contents="call set_uuid('ed997280-1ec8-4509-be83-f35426e1deff') as uuid"
    )
    node = do_call(None, token)

    context = RenderContext({"set_uuid": lambda uuid: uuid})
    node.render(context)

    assert context["uuid"] == "ed997280-1ec8-4509-be83-f35426e1deff"


def test_object():
    class TestObject:
        def __init__(self, name):
            self.name = name

    token = Token(TokenType.BLOCK, contents="call set_name(obj) as name")
    node = do_call(None, token)

    context = RenderContext({"obj": TestObject("Billy"), "set_name": lambda obj: obj.name})
    node.render(context)

    assert context["name"] == "Billy"


def test_dictionary_function():
    def get_name(value):
        return f"{value}!"

    token = Token(TokenType.BLOCK, contents="call dictionary.get_name('Sally') as name")
    node = do_call(None, token)

    context = RenderContext({"dictionary": {"get_name": get_name}})
    node.render(context)

    assert context["name"] == "Sally!"


def test_object_function():
    class TestObject:
        def set_name(self, value):
            self.name = value

    token = Token(TokenType.BLOCK, contents="call obj.set_name('Sally')")
    node = do_call(None, token)

    context = Context({"obj": TestObject()})
    node.render(context)

    assert context["obj"].name == "Sally"


def test_object_function_kwarg():
    class TestObject:
        def set(self, name: str = ""):
            self.name = name

    token = Token(TokenType.BLOCK, contents="call obj.set(name='Joe')")
    node = do_call(None, token)

    context = Context({"obj": TestObject()})
    node.render(context)

    assert context["obj"].name == "Joe"


def test_nested_object_function():
    class TestObject:
        class NestedObject:
            def __init__(self, name):
                self.name = name

            def set_name(self, value):
                self.name = value

        def __init__(self, name):
            self.nested = self.NestedObject(name)

    token = Token(TokenType.BLOCK, contents="call obj.nested.set_name('Object2')")
    node = do_call(None, token)

    context = Context({"obj": TestObject("Object1")})
    node.render(context)

    assert context["obj"].nested.name == "Object2"


def test_object_function_with_return():
    class TestObject:
        def __init__(self, name):
            self.name = name

        def get_name(self):
            return self.name + "!"

    token = Token(TokenType.BLOCK, contents="call obj.get_name as name")
    node = do_call(None, token)

    context = RenderContext({"obj": TestObject("bob")})
    node.render(context)

    assert context["name"] == "bob!"


def test_object_function_with_parens_with_return():
    class TestObject:
        def __init__(self, name):
            self.name = name

        def get_name(self):
            return self.name + "!"

    token = Token(TokenType.BLOCK, contents="call obj.get_name() as name")
    node = do_call(None, token)

    context = RenderContext({"obj": TestObject("bob")})
    node.render(context)

    assert context["name"] == "bob!"


def test_args_return_tuple():
    def set_names(*names):
        return names

    token = Token(TokenType.BLOCK, contents="call set_names(*names) as names")
    node = do_call(None, token)

    context = RenderContext({"set_names": set_names, "names": ["bob", "jane"]})
    node.render(context)

    # Splatted args are a tuple
    assert context["names"] == ("bob", "jane")


def test_args():
    def set_names(*names):
        return names[0] + " - " + names[1]

    token = Token(TokenType.BLOCK, contents="call set_names(*names) as result")
    node = do_call(None, token)

    context = RenderContext({"set_names": set_names, "names": ["bob", "jane"]})
    node.render(context)

    assert context["result"] == "bob - jane"


def test_args_2():
    def set_names(name1, name2):
        return name1 + " + " + name2

    token = Token(TokenType.BLOCK, contents="call set_names(*names) as result")
    node = do_call(None, token)

    context = RenderContext({"set_names": set_names, "names": ["bob", "jane"]})
    node.render(context)

    assert context["result"] == "bob + jane"


def test_args_ints():
    def multiply(*args):
        product = 1

        for a in args:
            product *= a

        return product

    token = Token(TokenType.BLOCK, contents="call multiply(*products) as result")
    node = do_call(None, token)

    context = RenderContext({"multiply": multiply, "products": [2, 3]})
    node.render(context)

    assert context["result"] == 6


def test_args_ints_2():
    def multiply(*args):
        product = 1

        for a in args:
            product *= a

        return product

    token = Token(TokenType.BLOCK, contents="call multiply(*[2, 4]) as result")
    node = do_call(None, token)

    context = RenderContext({"multiply": multiply})
    node.render(context)

    assert context["result"] == 8


def test_kwargs_resolve_kwarg():
    def set_names(**kwargs):
        return kwargs["first_name"] + " " + kwargs["last_name"]

    token = Token(TokenType.BLOCK, contents="call set_names(**names) as result")
    node = do_call(None, token)

    context = RenderContext(
        {"set_names": set_names, "names": {"first_name": "sue", "last_name": "smith"}}
    )
    node.render(context)

    assert context["result"] == "sue smith"


def test_kwargs_dictionary():
    def set_names(**kwargs):
        return kwargs["first_name"] + " " + kwargs["last_name"]

    token = Token(
        TokenType.BLOCK,
        contents="call set_names(**{'first_name': 'rachel', 'last_name': 'jones'}) as result",
    )
    node = do_call(None, token)

    context = RenderContext({"set_names": set_names})
    node.render(context)

    assert context["result"] == "rachel jones"


def test_kwargs_resolve_values():
    def set_names(**kwargs):
        return kwargs["first"] + " " + kwargs["last"]

    token = Token(
        TokenType.BLOCK,
        contents="call set_names(**{'first': first_name, 'last': last_name}) as result",
    )
    node = do_call(None, token)

    context = RenderContext({"set_names": set_names, "first_name": "jerry", "last_name": "larks"})
    node.render(context)

    assert context["result"] == "jerry larks"


def test_kwargs_resolve_keys():
    def set_names(**kwargs):
        return kwargs["first_name"] + " " + kwargs["last_name"]

    token = Token(
        TokenType.BLOCK,
        contents="call set_names(**{first_name_key: 'gerald', last_name_key: 'parks'}) as result",
    )
    node = do_call(None, token)

    context = RenderContext(
        {"set_names": set_names, "first_name_key": "first_name", "last_name_key": "last_name"}
    )
    node.render(context)

    assert context["result"] == "gerald parks"


def test_chained_functions():
    class TestObject:
        def __init__(self, first_value):
            self.first_value = first_value

        def second(self, second_value):
            return f"{self.first_value} | {second_value}!"

    def first(first_value):
        return TestObject(first_value)

    token = Token(TokenType.BLOCK, contents="call first('rachel').second('jones') as result")
    node = do_call(None, token)

    context = RenderContext({"first": first})
    node.render(context)

    assert context["result"] == "rachel | jones!"


def test_arg_attribute(rf, django_user_model):
    request = rf.get("/")
    request.user = User()

    token = Token(TokenType.BLOCK, contents="call check_user(request.user) as result")
    node = do_call(None, token)

    context = RenderContext({"check_user": lambda user: user.is_anonymous, "request": request})
    node.render(context)

    assert context["result"] is False


def test_arg_multiple_attributes(rf, django_user_model):
    request = rf.get("/")
    request.user = User()

    token = Token(TokenType.BLOCK, contents="call check_user(request.user.is_anonymous) as result")
    node = do_call(None, token)

    context = RenderContext({"check_user": lambda t: t, "request": request})
    node.render(context)

    assert context["result"] is False


def test_arg_multiple_attributes_id(rf, django_user_model):
    request = rf.get("/")
    request.user = User(id=3)

    token = Token(TokenType.BLOCK, contents="call check_user(request.user.id) as result")
    node = do_call(None, token)

    context = RenderContext({"check_user": lambda t: t, "request": request})
    node.render(context)

    assert context["result"] == 3


def test_arg_attribute_function(rf, django_user_model):
    request = rf.get("/")
    request.user = User(id=3)

    token = Token(
        TokenType.BLOCK, contents="call check_user(request.user.get_user_permissions()) as result"
    )
    node = do_call(None, token)

    context = RenderContext({"check_user": lambda t: t, "request": request})
    node.render(context)

    assert context["result"] == set()


@pytest.mark.django_db
def test_model():
    Book.objects.create(id=1, title="Tom Sawyer")

    token = Token(TokenType.BLOCK, contents="call Book.objects.filter(id=1).first() as book")
    node = do_call(None, token)

    context = RenderContext({"Book": Book})
    node.render(context)

    assert "book" in context
    assert isinstance(context["book"], Book)
    assert context["book"].title == "Tom Sawyer"


def test_missing_template_variable():
    token = Token(TokenType.BLOCK, contents="call set_name(name) as name")
    node = do_call(None, token)

    context = RenderContext({"set_name": lambda obj: obj[0]})

    with pytest.raises(VariableDoesNotExist):
        node.render(context)


def test_dictionary_arg_is_resolved_on_every_render():
    template = Template("{% load dj_angles %}{% call get_name({'name': user}) %}")
    get_name = lambda obj: obj["name"]  # noqa: E731

    assert template.render(Context({"get_name": get_name, "user": "alice"})) == "alice"
    assert template.render(Context({"get_name": get_name, "user": "bob"})) == "bob"


def test_dictionary_arg_is_not_shared_between_templates():
    source = "{% load dj_angles %}{% call get_name({'name': user}) %}"
    get_name = lambda obj: obj["name"]  # noqa: E731

    assert Template(source).render(Context({"get_name": get_name, "user": "alice"})) == "alice"
    assert Template(source).render(Context({"get_name": get_name, "user": "bob"})) == "bob"


def test_dictionary_in_unpacked_args_is_not_changed():
    template = Template("{% load dj_angles %}{% call get_name(*people) %}")
    people = [{"name": "1"}]

    template.render(Context({"get_name": lambda obj: obj["name"], "people": people}))

    assert people == [{"name": "1"}]


def test_dictionary_and_list_args_with_other_args():
    template = Template(
        "{% load dj_angles %}{% call add({'a': one}, [two], 3, b=[one]) as result %}{{ result }}"
    )
    context = Context(
        {"add": lambda a, b_list, c, b: a["a"] + b_list[0] + c + b[0], "one": 1, "two": 2}
    )

    assert template.render(context) == "7"


@pytest.mark.parametrize("tag", ["call get_html()", "call data.get_html()"])
def test_output_is_escaped(tag):
    template = Template(f"{{% load dj_angles %}}{{% {tag} %}}")
    get_html = lambda: "<script>"  # noqa: E731

    assert (
        template.render(Context({"get_html": get_html, "data": {"get_html": get_html}}))
        == "&lt;script&gt;"
    )


def test_output_marked_safe_is_not_escaped():
    template = Template("{% load dj_angles %}{% call get_html() %}")

    assert template.render(Context({"get_html": lambda: mark_safe("<b>")})) == "<b>"


def test_output_is_not_escaped_when_autoescape_is_off():
    template = Template(
        "{% load dj_angles %}{% autoescape off %}{% call get_html() %}{% endautoescape %}"
    )

    assert template.render(Context({"get_html": lambda: "<b>"})) == "<b>"


def test_template_output_is_not_escaped_twice():
    template = Template(
        "{% load dj_angles %}{% template bold(text) %}<b>{{ text }}</b>{% endtemplate %}{% call bold(name) %}"
    )

    assert template.render(Context({"name": "<i>"})) == "<b>&lt;i&gt;</b>"
