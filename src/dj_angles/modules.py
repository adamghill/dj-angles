from importlib.util import find_spec


def is_module_available(module_name: str) -> bool:
    """Helper method to check if a module is available."""

    try:
        return find_spec(module_name) is not None
    except ModuleNotFoundError:
        # The parent of a dotted module name is missing
        return False
