from flask import Request


def get_pagination_args(request: Request):
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 20))
    q = request.args.get("q")

    return [page, page_size, q]
