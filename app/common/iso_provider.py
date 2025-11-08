from datetime import date, datetime, timezone
from flask.json.provider import DefaultJSONProvider


class ISOJSONProvider(DefaultJSONProvider):
    def default(self, o):
        if isinstance(o, datetime):
            return o.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')

        if isinstance(o, date):
            return o.isoformat()

        return super().default(o)
