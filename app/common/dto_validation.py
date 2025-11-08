from typing import Annotated
from pydantic import (StringConstraints)

NameStr = Annotated[str, StringConstraints(
    min_length=1, max_length=120, strip_whitespace=True)]
