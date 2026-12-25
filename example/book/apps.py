from django.apps import AppConfig


class Config(AppConfig):
    # "book" for the example project, and "example.book" for the tests of the library
    name = __name__.rpartition(".")[0]
