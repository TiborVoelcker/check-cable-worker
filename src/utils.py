import js
from pyodide.ffi import to_js


def dict_to_js(d: dict) -> js.Object:
    return to_js(d, dict_converter=js.Object.fromEntries)


def log(*args) -> None:
    js.console.log(*args)


def debug(*args) -> None:
    js.console.debug(*args)


def info(*args) -> None:
    js.console.info(*args)


def error(*args) -> None:
    js.console.error(*args)
