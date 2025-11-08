import re


def slugify(value: str) -> str:
    value = value.strip().lower()

    # reemplaza no-alfa por guión
    value = re.sub(r"[^a-z0-9]+", "-", value)

    # elimina guiones duplicados y extremos
    value = re.sub(r"-+", "-", value).strip("-")

    return value or "n-a"
