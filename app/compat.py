from importlib.metadata import PackageNotFoundError, version

from packaging.version import Version


class CompatibilityError(RuntimeError):
    pass


def _installed(name: str) -> Version:
    try:
        return Version(version(name))
    except PackageNotFoundError as exc:
        raise CompatibilityError(f"Required package '{name}' is not installed") from exc


def check_compatibility() -> dict[str, str]:
    """Fail fast before ingestion if the validated major-version combination is unsupported."""
    pydantic = _installed("pydantic")
    gx = _installed("great-expectations")

    if pydantic.major != 2:
        raise CompatibilityError(f"Pydantic v2 is required; found {pydantic}")
    if gx.major != 1:
        raise CompatibilityError(f"Great Expectations v1.x is required by this adapter; found {gx}")
    return {"pydantic": str(pydantic), "great_expectations": str(gx)}
