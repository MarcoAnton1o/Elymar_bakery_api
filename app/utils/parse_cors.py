def parse_cors(env_value: str | None):
    if not env_value:
        return "*"
    val = env_value.strip()

    if val == "*" or val == '["*"]':
        return "*"
    # lista explícita separada por comas
    return [o.strip() for o in val.split(",") if o.strip()]
