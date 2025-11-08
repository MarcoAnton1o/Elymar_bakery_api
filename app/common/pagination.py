from math import ceil


def paginate(query, page: int, page_size: int):
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    return {
        "items": items,
        "meta": {
            "page": page,
            "page_size": page_size,
            "pages": ceil(total / page_size) if page_size else 1,
            "total": total,
        },
    }
