"""Metal Shading Language grammar for tree-sitter

``language()`` returns a native ``tree_sitter.Language`` object that is
compatible with both the legacy tree-sitter 0.20.x line (the last line that
ships CPython 3.7+ wheels) and the modern tree-sitter 0.21+ line.
"""

import ctypes

import tree_sitter

# `__version__` is the one place the release number is written. pyproject.toml
# reads it from here with `attr` -- setuptools parses the literal with an AST
# reader rather than importing this module, which is required here because the
# module needs `_binding` and that extension does not exist until after the
# build. The published metadata and this attribute therefore cannot disagree.
__version__ = "0.1.3"


def _library():
    """Resolve the shared-extension file backing this package."""
    from . import _binding

    return _binding.__file__


def _capsule_pointer(capsule):
    """Return the integer TSLanguage address held by a PyCapsule.

    tree-sitter 0.21.x expects the address plus the grammar name
    (``Language(ptr, name)``), while 0.22 accepts the address alone and 0.23+
    accepts the capsule itself.
    """
    get_pointer = ctypes.pythonapi.PyCapsule_GetPointer
    get_pointer.restype = ctypes.c_void_p
    get_pointer.argtypes = [ctypes.py_object, ctypes.c_char_p]
    return get_pointer(capsule, b"tree_sitter.Language")


def language():
    """Return a tree-sitter Language object for Metal Shading Language.

    On the legacy tree-sitter 0.20.x line the grammar module exports the raw
    ``tree_sitter_metal`` symbol, so the shared extension is loaded directly
    through ``ctypes``. On the modern line the ``_binding`` module returns a
    ``PyCapsule`` that ``tree_sitter.Language`` wraps. Both forms return the
    same native ``tree_sitter.Language`` stream so callers can hand it to a
    ``tree_sitter.Parser`` regardless of the installed tree-sitter version.
    """
    try:
        # Modern path: _binding.language() returns a PyCapsule.
        from ._binding import language as _lang_capsule
    except (AttributeError, ImportError):  # pragma: no cover - defensive
        _lang_capsule = None

    if _lang_capsule is not None:
        capsule = _lang_capsule()
        # 0.23+ wraps the capsule with Language(capsule).
        try:
            return tree_sitter.Language(capsule)
        except (TypeError, ValueError):
            pass

        # 0.21.x takes (ptr, name); 0.22.x takes (ptr,).
        try:
            pointer = _capsule_pointer(capsule)
        except (TypeError, ValueError, ctypes.ArgumentError):
            pointer = None
        if pointer is not None:
            for args in ((pointer, "metal"), (pointer,)):
                try:
                    return tree_sitter.Language(*args)
                except (TypeError, ValueError):
                    continue

    # Legacy path: tree-sitter 0.20.x Language(library_path, name) loads the
    # dynamic library and looks up the tree_sitter_metal symbol.
    return tree_sitter.Language(_library(), "metal")
